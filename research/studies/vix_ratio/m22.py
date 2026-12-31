import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from math import erf,sqrt
exec(open('/tmp/vxs/m14.py').read().split("# --- proxy normalizado")[0])
OUT='/mnt/project-files/vix-ratio/'
I=spy.loc['2005-01-01':'2026-12-30'].index
px={'SPY':spy.reindex(I),'QQQ':yh('QQQ').reindex(I),'IWM':yh('IWM').reindex(I)}
iv={'SPY':al(fred('VIXCLS')).reindex(I),'QQQ':al(fred('VXNCLS')).reindex(I),'IWM':al(fred('RVXCLS')).reindex(I)}
r={k:np.log(v.ac).diff() for k,v in px.items()}
rv={k:np.sqrt((r[k]**2).rolling(20).mean()*252)*100 for k in px}
cashI=cash.reindex(I)
def nw(y,X,L):
    X=np.c_[np.ones(len(X)),X]; b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b; XtXi=np.linalg.inv(X.T@X); S=(X*e[:,None]).T@(X*e[:,None])
    for l in range(1,L+1):
        g=(X[l:]*e[l:,None]).T@(X[:-l]*e[:-l,None]); S+=(1-l/(L+1))*(g+g.T)
    V=XtXi@S@XtXi; return b,b/np.sqrt(np.diag(V))
def pv(t): return 2*(1-0.5*(1+erf(abs(t)/sqrt(2))))
pairs=[('QQQ','SPY'),('IWM','SPY'),('QQQ','IWM')]
COST=0.0001  # 1 pb por pata y lado (futuros)
tests=[];strat={}
for a,b in pairs:
    dis=np.log((iv[a]/iv[b])/(rv[a]/rv[b]))
    ivs=np.log(iv[a]/iv[b])
    # beta de a sobre b con 252 días conocidos
    ra,rb=px[a].ac.pct_change(),px[b].ac.pct_change()
    beta=(ra.rolling(252).cov(rb)/rb.rolling(252).var())
    def rel(h):  # retorno relativo beta-neutral desde la apertura t+1 hasta el cierre t+h
        fa=px[a].ac.shift(-h)/px[a].ao.shift(-1)-1; fb=px[b].ac.shift(-h)/px[b].ao.shift(-1)-1; return fa-beta*fb
    mom=np.log(px[a].ac/px[b].ac)-np.log(px[a].ac/px[b].ac).shift(63)
    rvr=np.log(rv[a]/rv[b]); lvl=iv['SPY']
    futrv={h:np.log(pd.Series(np.sqrt((r[a]**2).rolling(h).mean().shift(-h)),index=I)/np.sqrt((r[b]**2).rolling(h).mean().shift(-h))) for h in (10,20)}
    for h in (10,20):
        d=pd.DataFrame({'y':rel(h),'dis':dis,'mom':mom,'rvr':rvr,'lvl':lvl,'frv':futrv[h]-rvr}).loc['2006-01-01':'2026-11-30'].dropna()
        Z=(d[['dis','mom','rvr','lvl']]-d[['dis','mom','rvr','lvl']].mean())/d[['dis','mom','rvr','lvl']].std()
        bb,t=nw(d.y.values*100,Z.values,h)
        b1,t1=nw(d.y.values*100,Z[['dis']].values,h)
        bv,tv=nw(d.frv.values,Z.values,h)  # ¿predice volatilidad relativa futura?
        res={'Par':f'{a}−β·{b}','h':h,'N':len(d),'β dislocación sola (% por 1σ)':b1[1],'t sola':t1[1],'β con controles':bb[1],'t NW':t[1],'p':pv(t[1]),'Predice vol relativa futura: β':bv[1],'t vol':tv[1]}
        for lab,(x0,x1) in {'06-15':('2006','2015'),'16-26':('2016','2026')}.items():
            dd=d.loc[x0:x1]; ZZ=(dd[['dis','mom','rvr','lvl']]-dd[['dis','mom','rvr','lvl']].mean())/dd[['dis','mom','rvr','lvl']].std()
            res['β '+lab],tt=nw(dd.y.values*100,ZZ.values,h)[0][1],nw(dd.y.values*100,ZZ.values,h)[1][1]; res['t '+lab]=tt
        tests.append(res)
    # estrategia walk-forward: cada viernes, regresión expansiva (purgada 20 d) de rel(20) sobre dis+controles → signo → long a / short β·b, 20 sesiones
    h=20; d=pd.DataFrame({'y':rel(h),'dis':dis,'mom':mom,'rvr':rvr,'lvl':lvl}).loc['2006-01-01':'2026-12-30']
    fri=[i for i,t_ in enumerate(d.index) if t_.dayofweek==4]
    pos=pd.Series(np.nan,index=d.index)
    for i in fri:
        if d.index[i]<pd.Timestamp('2011-01-01'): continue
        tr=d.iloc[:max(i-h,0)].dropna()
        if len(tr)<750: continue
        xc=['dis','mom','rvr','lvl']; mu,sg=tr[xc].mean(),tr[xc].std()
        bta=np.linalg.lstsq(np.c_[np.ones(len(tr)),((tr[xc]-mu)/sg).values],tr.y.values,rcond=None)[0]
        x=d[xc].iloc[i]
        if x.isna().any(): continue
        pos.iloc[i]=np.sign(np.r_[1,((x-mu)/sg).values]@bta)
    pos=pos.ffill().fillna(0)
    # P&L diario: pata a long·pos, pata b short·pos·β; ejecución apertura siguiente
    wa=pos.shift(1); wb=-(pos*beta).shift(1)
    def leg(p,w,wprev):
        on=p.ao/p.ac.shift(1)-1; intr=p.ac/p.ao-1; return wprev*on+w*intr
    pnl=leg(px[a],wa,wa.shift(1))+leg(px[b],wb,wb.shift(1))-(wa.diff().abs()+wb.diff().abs())*COST
    strat[f'{a}/{b}']=pnl.loc['2011-01-01':'2026-12-30'].fillna(0)
T=pd.DataFrame(tests); p_=T.p.values; o=np.argsort(p_); m=len(p_); holm=np.empty(m); acc=0
for k,i in enumerate(o): acc=max(acc,min(1,(m-k)*p_[i])); holm[i]=acc
T['p Holm']=holm; pd.set_option('display.width',280); print(T.round(3).to_string(index=False)); T.round(4).to_csv(OUT+'m22_contrastes.csv',index=False)
print('\n== Estrategia walk-forward 2011-2026 (long/short beta-neutral, 20 sesiones, revisión semanal) ==')
rows=[]; rng=np.random.default_rng(9)
for k,s in list(strat.items())+[('Cartera de los 3 pares',sum(strat.values())/3)]:
    eq=(1+s).cumprod(); y=len(s)/252; sh=s.mean()/s.std()*np.sqrt(252)
    n=len(s); blk=20; nb=n//blk+1; bs=[]
    for _ in range(2000):
        ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; x=s.values[ix]; bs.append(x.mean()/x.std()*np.sqrt(252))
    rows.append({'Par':k,'CAGR %':(eq.iloc[-1]**(1/y)-1)*100,'Vol %':s.std()*np.sqrt(252)*100,'Sharpe':sh,'MaxDD %':(eq/eq.cummax()-1).min()*100,'P(Sharpe≤0)':(np.array(bs)<=0).mean(),'Sharpe 11-18':s.loc['2011':'2018'].mean()/s.loc['2011':'2018'].std()*np.sqrt(252),'Sharpe 19-26':s.loc['2019':'2026'].mean()/s.loc['2019':'2026'].std()*np.sqrt(252)})
S_=pd.DataFrame(rows); print(S_.round(3).to_string(index=False)); S_.round(4).to_csv(OUT+'m22_estrategia.csv',index=False)
pd.to_pickle(strat,'/tmp/vxs/m22.pkl')
