"""Data, backtests and figures for the FOMC window validation report (HB49 with futures, real costs, leverage, walk-forward).
Research period 2000-2025; the 8 meetings of 2026 were opened on 26 Dec 2026 by the owner's decision and are reported apart.
Writes /tmp/fomcpdf/data.pkl and the figures. Run: python3 data.py"""
import sys, os, pickle, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
warnings.filterwarnings('ignore')
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#999',
                     'xtick.color': '#555', 'ytick.color': '#555'})
B, O, GR = '#257de0', '#f47230', '#9aa0a6'
OUT = '/tmp/fomcpdf'; os.makedirs(OUT, exist_ok=True)
CAP = 50000.0
PRIMARY = 'ZB=F'
PRODUCTS = ['ZF=F', 'ZN=F', 'ZB=F', 'UB=F']          # TN=F left out: Yahoo's series does not track the yield model
NAME = {'ZF=F': '5 años (ZF)', 'ZN=F': '10 años (ZN)', 'ZB=F': 'Bono (ZB)', 'UB=F': 'Ultra bono (UB)'}
MARGIN = {'ZF=F': 1700, 'ZN=F': 2300, 'ZB=F': 4300, 'UB=F': 6400}   # approx. IBKR initial margin, $ (Dec 2026)
rng = np.random.default_rng(7)

Y = yields(); FD = fomc(); EU = eurusd()
sr8 = lambda x: x.mean() / x.std() * np.sqrt(8) if len(x) > 2 and x.std() > 0 else np.nan

def meeting_idx(ix, dates, lo=3, hi=5):
    ii = np.searchsorted(ix.values, dates.values)
    return ii[(ii >= lo) & (ii < len(ix) - hi)]

def trades(sym, a=-1, b=1, n=1, extra_ticks=0.0, R=None, dates=None, short=None):
    """Long n contracts from the close of day t+a-1 to the close of day t+b (t = first trading day on or after the
    scheduled meeting). short=(c, d) adds a short leg from the close of t+c-1 to the close of t+d."""
    R = clean_returns(sym, Y=Y).iloc[1:] if R is None else R
    ix = R.index; dates = FD if dates is None else dates
    ii = meeting_idx(ix, dates, lo=1 - a + 1, hi=max(b, short[1] if short else 0) + 1)
    sc = side_cost(sym, extra_ticks); m = SPEC[sym][0]; rows = []
    for t in ii:
        g = R.pnl.iloc[t + a:t + b + 1].sum() * n; c = 2 * sc * n
        if short:
            g -= R.pnl.iloc[t + short[0]:t + short[1] + 1].sum() * n; c += 2 * sc * n
        fx = EU.asof(ix[t + a - 1])
        rows.append(dict(t=ix[t], entrada=ix[t + a - 1], salida=ix[t + b], p_in=R.px.iloc[t + a - 1], p_out=R.px.iloc[t + b],
                         bruto=g, coste=c, neto=g - c, fx=fx, neto_eur=(g - c) / fx, nominal=R.px.iloc[t + a - 1] * m * n,
                         roll=bool(R.roll.iloc[t + a:t + b + 1].any())))
    return pd.DataFrame(rows).set_index('t')

def stats(T, cap=CAP):
    yrs = (T.index[-1] - T.index[0]).days / 365.25 + 1 / 8
    eq = T.neto_eur.cumsum(); dd = eq - eq.cummax()
    y = T.groupby(T.index.year).neto_eur.sum()
    s = (T.neto_eur < 0).astype(int); streak = int((s.groupby((s != s.shift()).cumsum()).cumsum() * s).max())
    return dict(n=len(T), total=T.neto_eur.sum(), per_year=T.neto_eur.sum() / yrs, sharpe=sr8(T.neto), hit=(T.neto > 0).mean(),
                avg_win=T.neto_eur[T.neto_eur > 0].mean(), avg_loss=T.neto_eur[T.neto_eur < 0].mean(),
                pf=T.neto_eur[T.neto_eur > 0].sum() / -T.neto_eur[T.neto_eur < 0].sum(), worst=T.neto_eur.min(), best=T.neto_eur.max(),
                maxdd=dd.min(), streak=streak, neg_years=int((y < 0).sum()), years=len(y), cost_total=(T.coste / T.fx).sum(),
                gross_total=(T.bruto / T.fx).sum(), nominal=T.nominal.mean(), start=T.index[0], end=T.index[-1], worst_year=y.min())

RR = {s: clean_returns(s, Y=Y).iloc[1:] for s in PRODUCTS}
D = {}

# 1. Products (1 contract each), research period and 2026
PR = {}
for s in PRODUCTS:
    T = trades(s, R=RR[s]); a = T.loc[:END]; b = T.loc['2026']
    st = stats(a); st.update(sd=a.neto.std(), y2026=b.neto_eur.sum(), sr_0815=sr8(a.loc['2008':'2015'].neto), sr_1625=sr8(a.loc['2016':].neto),
                             margin=MARGIN[s], cost_rt=2 * side_cost(s), rolls=int(a.roll.sum()))
    PR[s] = st
D['PR'] = PR

# 2. Primary product
T = trades(PRIMARY, R=RR[PRIMARY]); TA = T.loc[:END].copy(); T26 = T.loc['2026'].copy()
S = stats(TA); D['S'] = S; D['TA'] = TA; D['T26'] = T26
Yr = TA.groupby(TA.index.year).agg(ops=('neto_eur', 'size'), neto=('neto_eur', 'sum'), acierto=('neto', lambda x: (x > 0).mean()), peor=('neto_eur', 'min'))
D['Yr'] = Yr
ERA = {}
for a_, b_ in (('2000', '2007'), ('2008', '2015'), ('2016', '2021'), ('2022', '2025')):
    x = TA.loc[a_:b_]; ERA[f'{a_}-{b_}'] = dict(n=len(x), sharpe=sr8(x.neto), eur_ano=x.neto_eur.sum() / (int(b_) - int(a_) + 1), hit=(x.neto > 0).mean())
D['ERA'] = ERA

# drawdown episodes (1 contract)
eq = TA.neto_eur.cumsum(); cm = eq.cummax(); ep = []; in_dd = False; start = eq.index[0]; trough = 0; tr_d = None
for d, v in eq.items():
    if v >= cm[d] - 1e-9:
        if in_dd: ep.append(dict(inicio=start, fondo=tr_d, recuperado=d, profundidad=trough, meses=(d - start).days / 30.4)); in_dd = False
        start = d; trough = 0
    else:
        in_dd = True
        if v - cm[d] < trough: trough = v - cm[d]; tr_d = d
if in_dd: ep.append(dict(inicio=start, fondo=tr_d, recuperado=None, profundidad=trough, meses=(eq.index[-1] - start).days / 30.4))
D['E'] = pd.DataFrame(ep).sort_values('profundidad').head(5)

# 3. Leverage: contracts per 50,000 EUR, Kelly
LV = {}
for n in (1, 2, 3):
    t = trades(PRIMARY, n=n, R=RR[PRIMARY]).loc[:END]; st = stats(t)
    LV[f'{n} ZB'] = dict(eur_ano=st['per_year'], pct=st['per_year'] / CAP, maxdd=st['maxdd'], peor=st['worst'], peor_ano=st['worst_year'],
                         nominal_x=t.nominal.mean() / t.fx.mean() / CAP, margen=n * MARGIN[PRIMARY])
for n in (1, 2, 3, 4):
    t = trades('ZN=F', n=n, R=RR['ZN=F']).loc[:END]; st = stats(t)
    LV[f'{n} ZN'] = dict(eur_ano=st['per_year'], pct=st['per_year'] / CAP, maxdd=st['maxdd'], peor=st['worst'], peor_ano=st['worst_year'],
                         nominal_x=t.nominal.mean() / t.fx.mean() / CAP, margen=n * MARGIN['ZN=F'])
D['LV'] = LV
yr_eur = TA.groupby(TA.index.year).neto_eur.sum()
mu, sd = yr_eur.mean() / CAP, yr_eur.std() / CAP
D['kelly'] = dict(mu=mu, sd=sd, f=mu / sd ** 2, half=mu / sd ** 2 / 2)

# 4. Costs
CO = {}
for k, xt in (('Base: comisión + tasas + medio tick', 0.0), ('+1 tick por lado', 1.0), ('+2 ticks por lado', 2.0)):
    t = trades(PRIMARY, extra_ticks=xt, R=RR[PRIMARY]).loc[:END]; st = stats(t)
    CO[k] = dict(coste_rt=2 * side_cost(PRIMARY, xt), eur_ano=st['per_year'], sharpe=st['sharpe'])
D['CO'] = CO

# 5. Walk-forward
# 5a. Pardo-style: re-optimise the window (first day a, last day b) every year on the previous 6 years, trade the next year.
GRID = [(a, b) for a in (-3, -2, -1, 0) for b in (0, 1, 2) if a <= b]
TG = {g: trades(PRIMARY, a=g[0], b=g[1], R=RR[PRIMARY]) for g in GRID}
WF = []; oos = []
for yr in range(2007, 2027):
    best, bsr = None, -9
    for g, t in TG.items():
        x = t.loc[str(yr - 6):str(yr - 1)].neto; s_ = sr8(x)
        if s_ > bsr: best, bsr = g, s_
    is_ret = TG[best].loc[str(yr - 6):str(yr - 1)].neto_eur.sum() / 6
    o = TG[best].loc[str(yr)]; oos.append(o)
    WF.append(dict(ano=yr, ventana=best, sr_is=bsr, eur_is=is_ret, eur_oos=o.neto_eur.sum(), frozen=TG[(-1, 1)].loc[str(yr)].neto_eur.sum()))
WF = pd.DataFrame(WF).set_index('ano'); OOS = pd.concat(oos)
w = WF.loc[:2025]
D['WF'] = WF; D['WFE'] = w.eur_oos.mean() / w.eur_is.mean()
D['WF_sr'] = dict(oos=sr8(OOS.loc[:END].neto), frozen=sr8(TA.loc['2007':].neto), oos_eur=w.eur_oos.mean(), frozen_eur=w.frozen.mean())
# 5b. Anchored, on the registered grid (FRED 10y/30y x window A/B), from 1990, chosen each year by past Sharpe
yy = Y[['DGS10', 'DGS30']].loc['1990':].dropna(); ix = yy.index
fr = {}
for sid, dur in (('DGS10', 8.0), ('DGS30', 17.0)):
    r = (-dur * yy[sid].diff() / 100).fillna(0.0)
    for wn, offs in (('A', (-1, 0, 1)), ('B', (0, 1))):
        p = np.zeros(len(ix))
        for t in meeting_idx(ix, FD, 2, 2):
            for k in offs: p[t + k] = 1
        p = pd.Series(p, index=ix); fr[f'{sid[3:]}y {wn}'] = p * r - p.diff().abs().fillna(0) * 1e-4
fr = pd.DataFrame(fr); AN = []; aser = []
for yr in range(2000, 2027):
    past = fr.loc[:str(yr - 1)]; k = (past.mean() / past.std()).idxmax()
    x = fr[k].loc[str(yr)]; aser.append(x); AN.append(dict(ano=yr, elegido=k, ret=x.sum()))
AN = pd.DataFrame(AN).set_index('ano'); aser = pd.concat(aser)
D['AN'] = AN; D['AN_sr'] = aser.loc[:END].mean() / aser.loc[:END].std() * np.sqrt(252)
D['AN_counts'] = AN.elegido.value_counts().to_dict()
D['GATE'] = {
    'HB49 ventana FOMC (30 años, días t-1 a t+1)': dict(oos=0.54, dsr=0.93, pbo=0.15, boot=0.010, placebo=0.003, sub='0,52 · 0,21 · 0,92', chosen='30y A en 5 de 5'),
    'HB50 corto días t+3 y t+4 (10 años)': dict(oos=0.39, dsr=0.78, pbo=0.09, boot=0.038, placebo=0.013, sub='0,38 · 0,11 · 0,59', chosen='10y d3-4 en 4 de 5')}

# 6. Placebo: shift every meeting by a random 10-30 trading days (either side), 2000 calendars
R = RR[PRIMARY]; ixp = R.index; base_ii = meeting_idx(ixp.copy()[:ixp.searchsorted(pd.Timestamp(END)) + 1], FD, 3, 5)
pn = R.pnl.values; sc = side_cost(PRIMARY)
def cal_sr(ii):
    v = np.array([pn[t - 1:t + 2].sum() - 2 * sc for t in ii]); return v.mean() / v.std() * np.sqrt(8)
real = cal_sr(base_ii); plc = []
lim = ixp.searchsorted(pd.Timestamp(END)) - 3
for _ in range(2000):
    sh = rng.integers(10, 31, len(base_ii)) * rng.choice([-1, 1], len(base_ii))
    ii = np.clip(base_ii + sh, 3, lim); plc.append(cal_sr(ii))
plc = np.array(plc); D['PL'] = dict(real=real, p=(plc >= real).mean(), p95=np.quantile(plc, .95), mean=plc.mean())

# 7. Bootstrap by meeting (10,000 resamples of 202 meetings) and losing-year odds
v = TA.neto.values; ve = TA.neto_eur.values
bs = np.array([sr8(pd.Series(v[rng.integers(0, len(v), len(v))])) for _ in range(10000)])
yrs_b = np.array([ve[rng.integers(0, len(ve), 8)].sum() for _ in range(20000)])
y3 = np.array([ve[rng.integers(0, len(ve), 24)].sum() for _ in range(20000)])
D['BS'] = dict(lo=np.quantile(bs, .05), hi=np.quantile(bs, .95), p_neg=(bs <= 0).mean(), p_year_neg=(yrs_b < 0).mean(),
               p_3y_neg=(y3 < 0).mean(), y_p05=np.quantile(yrs_b, .05), y_p50=np.median(yrs_b))

# 8. Sensitivity of the window (first day a, last day b), 2000-2025
HEAT = pd.DataFrame(index=[-3, -2, -1, 0], columns=[0, 1, 2], dtype=float)
for (a, b), t in TG.items(): HEAT.loc[a, b] = sr8(t.loc[:END].neto)
D['HEAT'] = HEAT

# 9. Catastrophe stop (fixed EUR per contract, intraday low; roll jumps shift the level)
m = SPEC[PRIMARY][0]; ST = []
for L in (None, 1000, 1500, 2000, 2500, 3000):
    pnl = []; hits = 0
    for t in base_ii:
        e = R.px.iloc[t - 2]; fx = EU.asof(ixp[t - 2]); out = R.pnl.iloc[t - 1:t + 2].sum(); hit = False
        if L:
            lvl = e - L * fx / m; adj = 0.0; run = 0.0
            for j in (-1, 0, 1):
                adj += R.jump.iloc[t + j]
                if R.l.iloc[t + j] - adj <= lvl:
                    fill = min(lvl, R.o.iloc[t + j] - adj); out = (fill - e) * m - SPEC[PRIMARY][1]; hit = True; break
        hits += hit; pnl.append((out - 2 * sc) / fx)
    p = pd.Series(pnl, index=ixp[base_ii]); e_ = p.cumsum()
    ST.append(dict(stop='sin stop' if L is None else f'{L:,} €'.replace(',', '.'), salidas=hits, eur_ano=p.sum() / S['n'] * 8,
                   sharpe=p.mean() / p.std() * np.sqrt(8), peor=p.min(), maxdd=(e_ - e_.cummax()).min()))
D['ST'] = pd.DataFrame(ST)

# 10. Variant: the cycle book on ZN (long t-1..t+1, short t+3..t+4) and the ZF month-end portfolio
CY = trades('ZN=F', short=(3, 4), R=RR['ZN=F']); D['CY'] = dict(full=stats(CY.loc[:END]), y2026=CY.loc['2026'].neto_eur.sum(),
                                                               long26=trades('ZN=F', R=RR['ZN=F']).loc['2026'].neto_eur.sum())
# ZF month-end, 2 contracts, last 3 trading days (same costs), monthly
Rz = RR['ZF=F']; iz = Rz.index; ym = iz.to_period('M'); kz = pd.Series(np.arange(len(iz)), index=iz)
fe = kz.groupby(ym).transform('count').values - kz.groupby(ym).cumcount().values
me = []
for i in np.where(fe == 1)[0]:
    if i < 3: continue
    g = Rz.pnl.iloc[i - 2:i + 1].sum() * 2 - 4 * side_cost('ZF=F'); me.append((iz[i], g / EU.asof(iz[i - 3])))
ME = pd.Series(dict(me)); ME = ME[ME.index.year < 2026]
FM = TA.neto_eur.groupby(TA.index.to_period('M')).sum(); MM = ME.groupby(ME.index.to_period('M')).sum()
J = pd.concat([MM.rename('me'), FM.rename('fomc')], axis=1).fillna(0.0).loc['2000-10':]
J['port'] = J.me + J.fomc
pe = J.port.cumsum()
D['PORT'] = dict(corr=J.me.corr(J.fomc), sr_me=J.me.mean() / J.me.std() * np.sqrt(12), sr_fomc=J.fomc.mean() / J.fomc.std() * np.sqrt(12),
                 sr_port=J.port.mean() / J.port.std() * np.sqrt(12), eur_port=J.port.sum() / (len(J) / 12),
                 dd_port=(pe - pe.cummax()).min(), dd_me=(J.me.cumsum() - J.me.cumsum().cummax()).min())

TZ = trades('ZN=F', R=RR['ZN=F']).loc[:END]; FZ = TZ.neto_eur.groupby(TZ.index.to_period('M')).sum()
J2 = pd.concat([MM.rename('me'), FZ.rename('fomc')], axis=1).fillna(0.0).loc['2000-10':]; J2['port'] = J2.me + J2.fomc; pz = J2.port.cumsum()
D['PORT_ZN'] = dict(corr=J2.me.corr(J2.fomc), sr_port=J2.port.mean() / J2.port.std() * np.sqrt(12), eur_port=J2.port.sum() / (len(J2) / 12),
                    dd_port=(pz - pz.cummax()).min(), eur_me=J2.me.sum() / (len(J2) / 12))

# 11. 2026, out of sample (opened 26 Dec 2026): frozen yield test and futures
d = Y[['DGS10', 'DGS30']].dropna().diff() * 100; ixd = d.index; f26 = FD[(FD >= '2026-01-01') & (FD <= '2026-12-31')]
ii = np.searchsorted(ixd.values, f26.values); win = set()
for t in ii: win.update(ixd[t + k] for k in (-1, 0, 1))
y26 = d.loc['2026']; wA = y26.index.isin(list(win))
D['Y26'] = dict(sum30=y26.DGS30[wA].sum(), mean30=y26.DGS30[wA].mean(), other30=y26.DGS30[~wA].mean(), sum10=y26.DGS10[wA].sum(),
                passed=bool(y26.DGS30[wA].sum() < 0 and y26.DGS30[wA].mean() < y26.DGS30[~wA].mean()), year30=y26.DGS30.sum())
D['W26'] = pd.DataFrame([dict(m=ixd[t], w30=d.DGS30.iloc[t - 1:t + 2].sum(), w10=d.DGS10.iloc[t - 1:t + 2].sum()) for t in ii]).set_index('m')

# 12. Day profile around meetings (ZB futures, $ per contract per day, 2000-2025)
prof = {}
for k in range(-6, 7):
    prof[k] = np.mean([R.pnl.iloc[t + k] for t in base_ii if t + k < len(R)])
D['prof'] = prof
pickle.dump(D, open(f'{OUT}/data.pkl', 'wb'))

# ---------- figures ----------
def save(name): plt.tight_layout(); plt.savefig(f'{OUT}/{name}.png'); plt.close()
fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=150)
ks = list(prof); ax.bar([str(k) for k in ks], [prof[k] for k in ks], color=[B if k in (-1, 0, 1) else '#c8ccd2' for k in ks], width=0.7)
ax.axhline(0, color='#999', lw=.7); ax.set_ylabel('$ por contrato y día'); ax.set_xlabel('Día hábil respecto a la reunión (0 = día de la decisión)')
ax.grid(axis='y', color='#eee'); save('f_profile')

eq1 = CAP + TA.neto_eur.cumsum(); dd1 = eq1 - eq1.cummax()
fig, ax = plt.subplots(2, 1, figsize=(7.2, 4.6), dpi=150, sharex=True, gridspec_kw={'height_ratios': [3, 1.2]})
ax[0].step(eq1.index, eq1.values, where='post', color=B, lw=1.6); ax[0].axhline(CAP, color='#bbb', lw=.7)
e26 = eq1.iloc[-1] + T26.neto_eur.cumsum(); ax[0].step(e26.index, e26.values, where='post', color=O, lw=1.6)
ax[0].text(e26.index[-1], e26.iloc[-1], '  2026', color=O, va='center', fontsize=8)
ax[0].set_ylabel('Capital (€)'); ax[0].grid(axis='y', color='#eee')
ax[1].fill_between(dd1.index, dd1.values, 0, step='post', color=O, alpha=.5, lw=0); ax[1].set_ylabel('Caída (€)'); ax[1].grid(axis='y', color='#eee')
ax[1].set_xlim(pd.Timestamp('2000-06-01'), pd.Timestamp('2027-03-01')); save('f_equity')

fig, ax = plt.subplots(figsize=(7.2, 2.5), dpi=150)
yy_ = list(Yr.neto) + [T26.neto_eur.sum()]; xx = list(Yr.index) + [2026]
ax.bar(xx, yy_, color=[(B if v > 0 else O) if x < 2026 else '#7f8c8d' for x, v in zip(xx, yy_)], width=0.7)
ax.axhline(0, color='#999', lw=.7); ax.set_ylabel('€ por año (1 ZB)'); ax.grid(axis='y', color='#eee'); save('f_years')

fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=150)
ax.hist(TA.neto_eur, bins=40, color=B, alpha=.85); ax.axvline(0, color='#999', lw=.7)
ax.set_xlabel('Resultado por reunión (€, 1 ZB)'); ax.set_ylabel('Reuniones'); save('f_hist')

fig, ax = plt.subplots(figsize=(7.2, 2.8), dpi=150)
o_ = OOS.neto_eur.groupby(OOS.index.year).sum().cumsum(); f_ = WF.frozen.cumsum()
ax.plot(f_.index, f_.values, color=B, lw=1.8, marker='o', ms=3, label='Regla congelada (t-1 a t+1)')
ax.plot(o_.index, o_.values, color=O, lw=1.8, marker='o', ms=3, label='Walk-forward: ventana reoptimizada cada año')
ax.axvspan(2025.5, 2026.5, color='#eee', lw=0); ax.text(2026, 1500, '2026', ha='center', fontsize=8, color='#555')
from matplotlib.ticker import MaxNLocator; ax.xaxis.set_major_locator(MaxNLocator(integer=True))
ax.axhline(0, color='#999', lw=.7); ax.set_ylabel('€ acumulados (1 ZB)'); ax.legend(frameon=False, fontsize=8, loc='upper left')
ax.grid(axis='y', color='#eee'); save('f_wf')

fig, ax = plt.subplots(figsize=(7.2, 2.5), dpi=150)
ax.hist(plc, bins=50, color='#c8ccd2'); ax.axvline(real, color=B, lw=2); ax.text(real, ax.get_ylim()[1] * .85, f'  real {real:.2f}'.replace('.', ','), color=B, fontsize=8)
ax.set_xlabel('Sharpe con calendarios falsos (reuniones movidas 10-30 días)'); ax.set_ylabel('Calendarios'); save('f_placebo')

fig, ax = plt.subplots(figsize=(4.6, 2.6), dpi=150)
hv = HEAT.values.astype(float); im = ax.imshow(np.nan_to_num(hv, nan=0), cmap='Blues', vmin=0, vmax=max(0.7, np.nanmax(hv)))
for i in range(hv.shape[0]):
    for j in range(hv.shape[1]):
        if not np.isnan(hv[i, j]): ax.text(j, i, f'{hv[i, j]:.2f}'.replace('.', ','), ha='center', va='center', fontsize=8,
                                          color='white' if hv[i, j] > 0.45 else '#222', fontweight='bold' if (i, j) == (2, 1) else 'normal')
        else: ax.text(j, i, '·', ha='center', va='center', color='#999')
ax.set_xticks(range(3)); ax.set_xticklabels(['t', 't+1', 't+2']); ax.set_yticks(range(4)); ax.set_yticklabels(['t-3', 't-2', 't-1', 't'])
ax.set_xlabel('Último día en posición'); ax.set_ylabel('Primer día en posición'); ax.spines[:].set_visible(False); save('f_heat')
print('ok', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in S.items() if k not in ('start', 'end')})
