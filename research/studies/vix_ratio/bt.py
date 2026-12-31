import json,sys,numpy as np,pandas as pd
D='/tmp/vx/'
def fred(s):
    x=pd.read_csv(D+s+'.csv',index_col=0,parse_dates=True).iloc[:,0]
    return pd.to_numeric(x,errors='coerce')
vix,vx3,tb=fred('VIXCLS'),fred('VXVCLS'),fred('DTB3')
r=json.load(open(D+'spy.json'))['chart']['result'][0]
spy=pd.Series(r['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(r['timestamp'],unit='s').normalize())
spy=spy[~spy.index.duplicated()]
df=pd.concat({'spy':spy,'vix':vix,'vx3':vx3,'tb':tb},axis=1).sort_index()
df=df[df.spy.notna()]
df[['vix','vx3','tb']]=df[['vix','vx3','tb']].ffill()
df['ratio']=df.vix/df.vx3
df['ret']=df.spy.pct_change()
df['cash']=df.tb/100/252
df['sma200']=df.spy.rolling(200).mean()
def pctrank(s,w):
    return s.rolling(w).apply(lambda a:(a[:-1]<a[-1]).mean()*100,raw=True)
COST=0.0002
def run(pos,start,end):
    p=pos.shift(1)  # signal at close t -> held from t to t+1
    x=df.loc[start:end]; p=p.loc[start:end].fillna(1)
    sw=p.diff().abs().fillna(0)
    sr=p*x.ret+(1-p)*x.cash-sw*COST
    eq=(1+sr).cumprod(); yrs=len(sr)/252
    cagr=eq.iloc[-1]**(1/yrs)-1; vol=sr.std()*np.sqrt(252)
    ex=sr-x.cash; sh=ex.mean()/ex.std()*np.sqrt(252)
    dd=(eq/eq.cummax()-1).min()
    return dict(cagr=cagr*100,vol=vol*100,sharpe=sh,maxdd=dd*100,inmkt=p.mean()*100,trades=int(sw.sum()/2)),sr
def strat(kind,w=252,th=70,lo=None):
    lo=th if lo is None else lo
    if kind=='bh': return pd.Series(1.0,index=df.index)
    if kind=='sma': return (df.spy>df.sma200).astype(float)
    pr=pctrank(df.ratio,w)
    pos=[];cur=1.0
    for v in pr.values:
        if np.isnan(v): pos.append(1.0);continue
        if cur==1 and v>th: cur=0.0
        elif cur==0 and v<lo: cur=1.0
        pos.append(cur)
    s=pd.Series(pos,index=df.index)
    if kind=='vx_or_sma': s=s*(df.spy>df.sma200).astype(float)
    return s
periods=[('2009-01-01','2026-12-31','completo 2009-2026'),('2009-01-01','2017-12-31','1a mitad'),('2018-01-01','2026-12-31','2a mitad')]
rows=[]
cands=[('Comprar y mantener','bh',{}),('Media 200 dias','sma',{}),('VIX/VIX3M p70 (1 año)','vx',{}),('VIX/VIX3M p70 salida / p63 entrada','vx',dict(lo=63)),('Ambos (fuera si cualquiera)','vx_or_sma',{})]
for name,k,kw in cands:
    pos=strat(k,**kw)
    for a,b,lab in periods:
        m,_=run(pos,a,b); m.update(strategy=name,period=lab); rows.append(m)
R=pd.DataFrame(rows).set_index(['period','strategy']).round(2)
pd.set_option('display.width',200); print(R)
print('\n--- sensibilidad (2009-2026): ventana x umbral, Sharpe / maxDD / trades')
S=[]
for w in (63,126,252,504):
    for th in (50,60,70,80,90,95):
        m,_=run(strat('vx',w=w,th=th),'2009-01-01','2026-12-31'); S.append((w,th,round(m['sharpe'],2),round(m['cagr'],1),round(m['maxdd'],1),m['trades'],round(m['inmkt'])))
print(pd.DataFrame(S,columns=['win','th','sharpe','cagr','maxdd','trades','inmkt%']).to_string(index=False))
# ratio > 1 rule (absolute backwardation)
for lvl in (0.9,0.95,1.0):
    pos=(df.ratio<=lvl).astype(float); m,_=run(pos,'2009-01-01','2026-12-31'); print('ratio<=',lvl,{k:round(v,2) if isinstance(v,float) else v for k,v in m.items()})
# Dec 2026 recent
pr=pctrank(df.ratio,252)
print(pd.DataFrame({'spy':df.spy,'ratio':df.ratio.round(3),'pct':pr.round(0),'sma200':df.sma200.round(1),'pos_vx':strat('vx')}).loc['2026-10-01':].to_string())
print(R[['cagr','vol','sharpe','maxdd','inmkt','trades']].to_string())
# smoothed: 5-day mean ratio, pct 252, p70
sm=df.ratio.rolling(5).mean(); prs=pctrank(sm,252)
pos=(prs<=70).astype(float).where(prs.notna(),1.0)
for a,b,lab in periods:
    m,_=run(pos,a,b); print('suavizado 5d',lab,{k:round(float(v),2) for k,v in m.items()})
# by year: drawdown per episode
for a,b,lab in [('2011-07-01','2011-12-31','2011'),('2015-08-01','2016-03-01','2015-16'),('2018-01-15','2018-04-30','feb18'),('2018-10-01','2019-01-31','q4 2018'),('2020-02-15','2020-06-30','covid'),('2022-01-01','2022-12-31','2022'),('2025-02-15','2025-05-31','abr 2025'),('2026-10-01','2026-12-30','oto 2026')]:
    out=[]
    for name,k,kw in cands[:3]:
        m,_=run(strat(k,**kw),a,b); out.append(f"{name[:14]} ret {((1+_).prod()-1)*100:.1f}% dd {m['maxdd']:.1f}%")
    print(lab,' | '.join(out))
