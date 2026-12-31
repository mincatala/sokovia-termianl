import glob,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from math import erf,sqrt
OUT='/mnt/project-files/vix-ratio/'; D='/tmp/vx/'
def P(*a): print(*a,flush=True)
fr=[]
for f in glob.glob(D+'vxf/*.csv'):
    try: x=pd.read_csv(f)
    except Exception: continue
    if 'Settle' not in x: continue
    x['date']=pd.to_datetime(x['Trade Date'],format='mixed'); x=x[x.Settle>0]
    if len(x)<5: continue
    if 'VX_' in f: exp=pd.Timestamp(f.split('VX_')[1][:10])
    else: exp=x.date.max()
    x=x[x.date<=exp]; x['exp']=exp; x['c']=f.split('/')[-1]; fr.append(x[['date','exp','c','Settle','Total Volume','Open Interest']])
F=pd.concat(fr); F=F.drop_duplicates(['date','exp'])
F.loc[F.date<pd.Timestamp('2007-03-26'),'Settle']/=10   # antes del 26-mar-2007 los precios iban ×10
vix=pd.read_csv(D+'VIXCLS.csv',index_col=0,parse_dates=True).iloc[:,0].pipe(pd.to_numeric,errors='coerce')
F=F[F.date>=pd.Timestamp('2006-01-01')]
bd=pd.Series(sorted(F.date.unique())); bpos={d:i for i,d in enumerate(bd)}
F['bdte']=F.apply(lambda r:bpos.get(r.exp,np.searchsorted(bd.values,np.datetime64(r.exp)))-bpos[r.date],axis=1)
F['cdte']=(F.exp-F.date).dt.days
# panel: front (bdte>=1) y segundo
rows=[]
for d,g in F.groupby('date'):
    g=g[g.bdte>=1].sort_values('exp')
    if len(g)<2 or d not in vix.index or np.isnan(vix.get(d,np.nan)): continue
    a,b=g.iloc[0],g.iloc[1]
    w=(b.cdte-30)/(b.cdte-a.cdte) if b.cdte!=a.cdte else 1
    cm=np.clip(w,0,1)*a.Settle+(1-np.clip(w,0,1))*b.Settle if a.cdte<30 else a.Settle
    rows.append({'date':d,'vix':vix[d],'f1':a.Settle,'f2':b.Settle,'e1':a.exp,'e2':b.exp,'bd1':a.bdte,'cd1':a.cdte,'cd2':b.cdte,'cm30':cm})
X=pd.DataFrame(rows).set_index('date')
P('Panel VX:',X.index[0].date(),'→',X.index[-1].date(),len(X),'días')
# precio del mismo contrato h días después y VIX en el vencimiento
S=F.set_index(['exp','date']).Settle
settle_at_exp={e:g.sort_values('date').Settle.iloc[-1] for e,g in F.groupby('exp') if g.date.max()==e}
X['basis']=X.f1-X.vix; X['basis_pct']=X.basis/X.vix; X['roll']=X.basis/X.bd1
X['vix_exp']=X.e1.map(settle_at_exp)  # liquidación (SOQ) del contrato
def fut_ahead(h):
    out=[]
    for d,r in X.iterrows():
        i=bpos[d]
        if r.bd1>h and i+h<len(bd): out.append(S.get((r.e1,bd[i+h]),np.nan))
        else: out.append(np.nan)
    return pd.Series(out,index=X.index)
def nw(y,Xm,L):
    Xm=np.c_[np.ones(len(Xm)),Xm]; b=np.linalg.lstsq(Xm,y,rcond=None)[0]; e=y-Xm@b; XtXi=np.linalg.inv(Xm.T@Xm); Sx=(Xm*e[:,None]).T@(Xm*e[:,None])
    for l in range(1,L+1):
        g=(Xm[l:]*e[l:,None]).T@(Xm[:-l]*e[:-l,None]); Sx+=(1-l/(L+1))*(g+g.T)
    V=XtXi@Sx@XtXi; return b,b/np.sqrt(np.diag(V))
def pv(t): return 2*(1-0.5*(1+erf(abs(t)/sqrt(2))))
# ---- A. ¿la base predice el futuro o el VIX? (hasta el vencimiento y a 10 días) ----
P('\n== A. Base → cambio del futuro vs cambio del VIX ==')
res=[]
for lab,(a,b) in {'2006-2011 (paper)':('2006','2011'),'2012-2026 (fuera del paper)':('2012','2026'),'2006-2026':('2006','2026')}.items():
    Y=X.loc[a:b].dropna(subset=['vix_exp'])
    Y=Y[Y.bd1>=5]
    # hasta el vencimiento: ΔF = SOQ − F ; ΔVIX = SOQ − VIX ; si F insesgado: ΔF ~ 0·base, ΔVIX ~ 1·base
    bF,tF=nw((Y.vix_exp-Y.f1).values,Y[['basis']].values,22); bV,tV=nw((Y.vix_exp-Y.vix).values,Y[['basis']].values,22)
    res.append({'Muestra':lab,'N':len(Y),'β ΔFuturo':bF[1],'t ΔFuturo':tF[1],'β ΔVIX':bV[1],'t ΔVIX (H0 β=1)':(bV[1]-1)/(bV[1]/tV[1]),'Prima media F−SOQ pts':(Y.f1-Y.vix_exp).mean()})
R=pd.DataFrame(res); pd.set_option('display.width',250); P(R.round(3).to_string(index=False)); R.round(4).to_csv(OUT+'m20_base_prediccion.csv',index=False)
# ---- B. VIX esperado por modelo propio y prima estimada ----
P('\n== B. E[VIX_T] con AR(1) expansivo sobre log VIX (horizonte = días al vencimiento) ==')
lv=np.log(vix.dropna()); E=pd.Series(np.nan,index=X.index); beta={}
dates=X.index
for k,d in enumerate(dates):
    if k%21==0 or not beta:
        hist=lv.loc[:d]
        for h in range(1,26): 
            y=hist.shift(-h).dropna(); x=hist.loc[y.index]
            y=y.iloc[:-h] if len(y)>h else y; x=x.loc[y.index]
            A_=np.c_[np.ones(len(x)),x.values]; beta[h]=np.linalg.lstsq(A_,y.values,rcond=None)[0]
            beta[h]=(beta[h],np.std(y.values-A_@beta[h]))
    h=int(min(max(X.bd1[d],1),25)); (b0,b1),s_=beta[h]
    E[d]=np.exp(b0+b1*np.log(X.vix[d])+0.5*s_**2)
X['evix']=E; X['prem']=X.f1-X.evix; X['prem_pct']=X.prem/X.f1
Y=X.dropna(subset=['vix_exp']); Y=Y[Y.bd1>=5]
P('Error del modelo vs SOQ (MAE pts): modelo %.2f · futuro %.2f · VIX actual %.2f'%((Y.evix-Y.vix_exp).abs().mean(),(Y.f1-Y.vix_exp).abs().mean(),(Y.vix-Y.vix_exp).abs().mean()))
b,t=nw((Y.vix_exp-Y.f1).values,Y[['prem']].values,22); P('ΔFuturo hasta vencimiento ~ prima estimada: β %.2f t %.2f (β −1 = la prima se pierde entera)'%(b[1],t[1]))
# ---- C. Estrategias con el futuro (P&L en puntos por contrato; retorno sobre nocional F) ----
P('\n== C. Estrategias ==')
def nxt(d):  # liquidación del mismo contrato front al día siguiente
    i=bpos[d]
    return S.get((X.e1[d],bd[i+1]),np.nan) if i+1<len(bd) else np.nan
X['f1_next']=[nxt(d) for d in X.index]
X['ret1']=(X.f1_next-X.f1)/X.f1   # retorno diario del front (se rota al llegar a 1 día)
COST=0.05/2  # medio tick por lado ≈ 0,025 pts
def strat(pos,name):
    p=pos.shift(1).fillna(0)  # decidido con el cierre de t-1 (VIX 16:15 y liquidación VX), ejecutado en t
    tc=(p.diff().abs().fillna(0))*COST/X.f1
    r=(p*X.ret1-tc).loc['2006-03':'2026-12'].dropna()
    eq=(1+r.clip(lower=-0.99)).cumprod(); y=len(r)/252
    w5=r.rolling(5).sum()
    return dict(Estrategia=name,CAGR=(eq.iloc[-1]**(1/y)-1)*100,Vol=r.std()*np.sqrt(252)*100,Sharpe=r.mean()/r.std()*np.sqrt(252),MaxDD=(eq/eq.cummax()-1).min()*100,PeorDía=r.min()*100,PeorSemana=w5.min()*100,Asimetría=r.skew(),CVaR1=np.mean(np.sort(r)[:max(1,int(len(r)*0.01))])*100,Expo=(p!=0).mean()*100,
                S1=r.loc['2006':'2011'].mean()/r.loc['2006':'2011'].std()*np.sqrt(252),S2=r.loc['2012':'2026'].mean()/r.loc['2012':'2026'].std()*np.sqrt(252)),r
strats={}
strats['Corto VX siempre (VRP pura)']=pd.Series(-1.0,index=X.index)
sc=pd.Series(np.select([X.roll>0.10,X.roll<-0.10],[-1.0,1.0],0.0),index=X.index); strats['Simon-Campasano (roll ±0,10/día)']=sc
strats['Corto solo en contango (base>0)']=pd.Series(np.where(X.basis>0,-1.0,0.0),index=X.index)
q=X.prem_pct.expanding(252).quantile(0.5)
strats['Corto si prima estimada > su mediana']=pd.Series(np.where(X.prem_pct>q,-1.0,0.0),index=X.index).where(q.notna(),0)
rows=[];R_={}
for k,v in strats.items():
    st,r=strat(v,k); rows.append(st); R_[k]=r
T=pd.DataFrame(rows).set_index('Estrategia'); P(T.round(2).to_string()); T.round(3).to_csv(OUT+'m20_estrategias.csv')
# episodios de cola
for k in ['Corto VX siempre (VRP pura)','Simon-Campasano (roll ±0,10/día)','Corto si prima estimada > su mediana']:
    r=R_[k]; P(k[:28].ljust(30),' | '.join(f"{lab} {((1+r.loc[a:b]).prod()-1)*100:+.0f}%" for lab,(a,b) in {'2008 oct':('2008-09-15','2008-11-30'),'2011 ago':('2011-07-25','2011-08-31'),'2015 ago':('2015-08-17','2015-08-31'),'2018 feb':('2018-02-01','2018-02-09'),'2020 mar':('2020-02-20','2020-03-31'),'2024 ago':('2024-07-31','2024-08-09'),'2025 abr':('2025-04-01','2025-04-15')}.items()))
# bootstrap por bloques: Simon-Campasano vs corto siempre (2012+)
a=R_['Simon-Campasano (roll ±0,10/día)'].loc['2012':]; b=R_['Corto VX siempre (VRP pura)'].loc['2012':]
rng=np.random.default_rng(3); n=len(a); blk=20; nb=n//blk+1; c=0
for _ in range(2000):
    ix=(rng.integers(0,n-blk,nb)[:,None]+np.arange(blk)).ravel()[:n]; x,y=a.values[ix],b.values[ix]; c+=(x.mean()/x.std()-y.mean()/y.std())<=0
P('2012-2026: P(Sharpe SC ≤ corto siempre) = %.3f'%(c/2000))
pd.to_pickle({'X':X,'R':R_},'/tmp/vxs/m20.pkl')
bad=X[(X.ret1.abs()>0.6)]; P('Días con |ret|>60 %:',len(bad)); P(bad[['vix','f1','f1_next','e1','bd1']].head(10).to_string())
