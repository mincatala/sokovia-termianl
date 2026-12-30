"""Month-end and FOMC window strategies with the iShares $ Treasury Bond 20+yr UCITS ETFs in IBKR (London):
DTLA (USD, accumulating) and DTLE (EUR hedged, distributing). Same costs as the month-end report: IBKR fixed 0.05 %
(min 3 GBP ≈ 3.5 EUR) + 1.5 EUR exchange/clearing per order, half spread 5 bp; DTLA adds two EUR/USD conversions
(IBKR 0.2 bp, min 2 USD). Prices: Yahoo daily closes adjusted for distributions, days with no trades left out.
Leverage 2x = margin loan of the same size at the IBKR benchmark (max(rate, 0)) + 1.5 % for the calendar days held.
Writes /tmp/fomcpdf/etf.pkl and figures."""
import sys, os, json, pickle, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
warnings.filterwarnings('ignore')
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#999', 'xtick.color': '#555', 'ytick.color': '#555'})
OUT = '/tmp/fomcpdf'; CAP = 50000.0; HALF_BP = 5.0
EU = eurusd(); FDATES = fomc(); Y = yields()
fee = lambda x: max(0.0005 * x, 3.5) + 1.5
FX_FEE = 2.0  # USD per conversion

def etf(sym):
    d = json.load(open(f'/tmp/opt/yh/{sym}.json'))['chart']['result'][0]; q = d['indicators']['quote'][0]
    f = pd.DataFrame({'o': q['open'], 'c': q['close'], 'v': q['volume'], 'ac': d['indicators']['adjclose'][0]['adjclose']},
                     index=pd.to_datetime(d['timestamp'], unit='s').normalize()).dropna()
    f = f[(f.index.dayofweek < 5) & (f.v > 0)]
    return f[~f.index.duplicated(keep='last')]

def rates():
    e = pd.read_csv('/tmp/opt/estr/estr.csv', usecols=['TIME_PERIOD', 'OBS_VALUE']); e = pd.Series(e.OBS_VALUE.values, index=pd.to_datetime(e.TIME_PERIOD)).sort_index()
    dfr = pd.read_csv('/tmp/opt/estr/dfr.csv', usecols=['TIME_PERIOD', 'OBS_VALUE']); dfr = pd.Series(dfr.OBS_VALUE.values, index=pd.to_datetime(dfr.TIME_PERIOD)).sort_index()
    eur = pd.concat([dfr.loc[:'2019-09-30'] - 0.08, e]).sort_index()
    fd = pd.read_parquet(H + 'fred_daily.parquet'); usd = fd[fd.sid == 'DTB3'].assign(d=lambda x: pd.to_datetime(x.ts).dt.tz_localize(None).dt.normalize()).set_index('d').v.sort_index()
    return eur, usd
EUR_R, USD_R = rates()

def windows_me(ix, exit_next=False):
    k = pd.Series(np.arange(len(ix)), index=ix); ym = ix.to_period('M')
    fe = k.groupby(ym).transform('count').values - k.groupby(ym).cumcount().values
    out = []; last_full = ix[-1] >= (ix[-1] + pd.offsets.BMonthEnd(0)) - pd.Timedelta(days=1)
    for i in np.where(fe == 4)[0]:
        if not last_full and ym[i] == ym[-1]: continue          # month not finished in the data
        j = i + 3 + (1 if exit_next else 0)
        if j < len(ix) and fe[i + 3] == 1: out.append((i, j))
    return out

def windows_fomc(ix, b=1):
    ii = np.searchsorted(ix.values, FDATES.values); ii = ii[(ii >= 3) & (ii < len(ix) - b - 1)]
    return [(t - 2, t + b) for t in ii]

def run(sym, wins, lev=1.0):
    f = etf(sym); ix = f.index; usd = sym == 'DTLA.L'; rows = []
    for i, j in wins(ix):
        d0, d1 = ix[i], ix[j]
        fx0, fx1 = (EU.asof(d0), EU.asof(d1)) if usd else (1.0, 1.0)
        notional_eur = CAP * lev
        pin = f.ac.iloc[i] * (1 + HALF_BP / 1e4); pout = f.ac.iloc[j] * (1 - HALF_BP / 1e4)
        sh = np.floor((notional_eur - 100) * fx0 / pin)                  # shares, price in the ETF's currency
        gross_ccy = sh * (pout - pin)
        fees_ccy = fee(sh * pin / fx0) * fx0 + fee(sh * pout / fx1) * fx1 + (2 * FX_FEE if usd else 0.0)
        # EUR P&L: for DTLA the EUR spent at fx0 comes back at fx1 (currency risk while held)
        if usd: pnl = (sh * pout - fees_ccy) / fx1 - sh * pin / fx0
        else: pnl = gross_ccy - fees_ccy
        days = (d1 - d0).days
        if lev > 1:
            r = EUR_R.asof(d0)                                                   # the loan is in EUR in both cases
            pnl -= (notional_eur - CAP) * (max(r, 0.0) + 1.5) / 100 * days / 360
        ccy_only = (sh * pin / fx1 - sh * pin / fx0) if usd else 0.0
        rows.append(dict(t=d1, entrada=d0, pnl=pnl, fees=fees_ccy / (fx1 if usd else 1), spread=sh * f.ac.iloc[i] * 2 * HALF_BP / 1e4 / fx0,
                         fx=ccy_only, ret=pnl / CAP, usd_ret=(pout / pin - 1)))
    return pd.DataFrame(rows).set_index('t')

def summ(T, ppy):
    a = T.loc[:END]; b = T.loc['2026']
    yrs = (a.index[-1] - a.index[0]).days / 365.25 + 1 / ppy
    eq = a.pnl.cumsum(); y = a.groupby(a.index.year).pnl.sum()
    return dict(n=len(a), start=a.index[0], eur_ano=a.pnl.sum() / yrs, sharpe=a.pnl.mean() / a.pnl.std() * np.sqrt(ppy), hit=(a.pnl > 0).mean(),
                maxdd=(eq - eq.cummax()).min(), worst=a.pnl.min(), fees_op=a.fees.mean(), fees_ano=a.fees.sum() / yrs, neg_years=int((y < 0).sum()), years=len(y),
                fx_sd=a.fx.std(), y2026=b.pnl.sum(), n2026=len(b), cost_op=(a.fees + a.get('spread', 0)).mean(),
                noFX_sharpe=(a.pnl - a.fx).mean() / (a.pnl - a.fx).std() * np.sqrt(ppy), noFX_eur=(a.pnl - a.fx).sum() / yrs)

R = {}
for sym in ('DTLA.L', 'DTLE.L'):
    R[('me', sym, 1)] = summ(run(sym, windows_me), 12)
    R[('me_next', sym, 1)] = summ(run(sym, lambda ix: windows_me(ix, True)), 12)
    R[('fomc', sym, 1)] = summ(run(sym, windows_fomc), 8)
    R[('fomc_b2', sym, 1)] = summ(run(sym, lambda ix: windows_fomc(ix, 2)), 8)
    R[('me', sym, 2)] = summ(run(sym, windows_me, 2.0), 12)
    R[('fomc', sym, 2)] = summ(run(sym, windows_fomc, 2.0), 8)

# futures over the same period (from the first DTLE month), same windows as the reports
START = '2017-10-01'
def fut_me(ncon=2):
    Rz = clean_returns('ZF=F', Y=Y).iloc[1:]; iz = Rz.index; rows = []
    for i, j in windows_me(iz):
        rows.append(dict(t=iz[j], pnl=(Rz.pnl.iloc[i + 1:j + 1].sum() * ncon - 2 * side_cost('ZF=F') * ncon) / EU.asof(iz[i]), fees=2 * side_cost('ZF=F') * ncon / EU.asof(iz[i]), fx=0.0))
    return pd.DataFrame(rows).set_index('t').loc[START:]
def fut_fomc(sym='ZB=F', ncon=1):
    Rb = clean_returns(sym, Y=Y).iloc[1:]; ib = Rb.index; rows = []
    for i, j in windows_fomc(ib):
        rows.append(dict(t=ib[j], pnl=(Rb.pnl.iloc[i + 1:j + 1].sum() * ncon - 2 * side_cost(sym) * ncon) / EU.asof(ib[i]), fees=2 * side_cost(sym) * ncon / EU.asof(ib[i]), fx=0.0))
    return pd.DataFrame(rows).set_index('t').loc[START:]
R[('me', 'ZF2', 1)] = summ(fut_me(2), 12)
R[('fomc', 'ZB1', 1)] = summ(fut_fomc('ZB=F', 1), 8)
R[('fomc', 'ZN1', 1)] = summ(fut_fomc('ZN=F', 1), 8)

# equity curves for the figure (1x)
EQ = {('me', s): run(s, windows_me).pnl.cumsum() for s in ('DTLA.L', 'DTLE.L')}
EQ.update({('fomc', s): run(s, windows_fomc).pnl.cumsum() for s in ('DTLA.L', 'DTLE.L')})
EQ[('me', 'ZF2')] = fut_me(2).pnl.cumsum(); EQ[('fomc', 'ZB1')] = fut_fomc('ZB=F', 1).pnl.cumsum()
pickle.dump(dict(R=R, EQ=EQ), open(f'{OUT}/etf.pkl', 'wb'))

B, O, G2 = '#257de0', '#f47230', '#7f8c8d'
fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.8), dpi=150, sharey=False)
for k, (st, title) in enumerate((('me', 'Fin de mes'), ('fomc', 'Ventana FOMC'))):
    a = ax[k]
    for key, col, lab in (((st, 'DTLA.L'), B, 'DTLA'), ((st, 'DTLE.L'), O, 'DTLE'), ((st, 'ZF2' if st == 'me' else 'ZB1'), G2, '2 ZF' if st == 'me' else '1 ZB')):
        e = EQ[key].loc[START:]
        a.step(e.index, e.values, where='post', color=col, lw=1.5, label=lab)
        a.text(e.index[-1], e.iloc[-1], f' {lab}', color=col, fontsize=7.5, va='center')
    a.axhline(0, color='#bbb', lw=.7); a.set_title(title, fontsize=9, loc='left'); a.grid(axis='y', color='#eee')
    a.axvspan(pd.Timestamp('2026-01-01'), pd.Timestamp('2026-12-31'), color='#f0f0f0', lw=0)
    import matplotlib.dates as mdates; a.xaxis.set_major_locator(mdates.YearLocator(2)); a.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
ax[0].set_ylabel('€ acumulados, 50.000 € sin apalancar'); plt.tight_layout(); plt.savefig(f'{OUT}/f_etf.png'); plt.close()
for k, v in R.items(): print(k, {kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk != 'start'}, v['start'].date())

# both strategies on the same 50,000 EUR (overlapping days use margin), per calendar year
COMB = {}
for s in ('DTLA.L', 'DTLE.L'):
    a = run(s, windows_me).pnl; b = run(s, windows_fomc).pnl
    m = pd.concat([a, b]).sort_index(); m = m.loc[:END]
    mm = m.groupby(m.index.to_period('M')).sum(); e = mm.cumsum()
    COMB[s] = dict(eur_ano=m.sum() / ((m.index[-1] - m.index[0]).days / 365.25), sharpe=mm.mean() / mm.std() * np.sqrt(12), maxdd=(e - e.cummax()).min(),
                   y2026=pd.concat([run(s, windows_me).pnl, run(s, windows_fomc).pnl]).loc['2026'].sum())
a = fut_me(2).pnl; b = fut_fomc('ZB=F', 1).pnl; m = pd.concat([a, b]).sort_index().loc[:END]; mm = m.groupby(m.index.to_period('M')).sum(); e = mm.cumsum()
COMB['2 ZF + 1 ZB'] = dict(eur_ano=m.sum() / ((m.index[-1] - m.index[0]).days / 365.25), sharpe=mm.mean() / mm.std() * np.sqrt(12), maxdd=(e - e.cummax()).min(),
                          y2026=pd.concat([fut_me(2).pnl, fut_fomc('ZB=F', 1).pnl]).loc['2026'].sum())
pickle.dump(dict(R=R, EQ=EQ, COMB=COMB), open(f'{OUT}/etf.pkl', 'wb'))
print(COMB)
