import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from math import erf,sqrt
exec(open('/tmp/vxs/m14.py').read().split("# --- proxy normalizado")[0])
OUT='/mnt/project-files/vix-ratio/'; LOG=[]
def logt(**k): LOG.append(k)
vr=vix/vx3
S=spy.loc['2005-01-01':'2026-12-30'].copy(); I=S.index; n=len(I)
r=np.log(S.ac).diff().fillna(0); r2=r**2; rr=r2.values
H=[5,10,20]; TG=[0.08,0.10,0.12,0.15]; WN=[10,20,40,60]; CAP=1.5; LAM=0.94
def pval(t): return 2*(1-0.5*(1+erf(abs(t)/sqrt(2))))
def nw(y,X,L,cl=None):
    X=np.c_[np.ones(len(X)),X]; b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b; XtXi=np.linalg.inv(X.T@X)
    if cl is None:
        Sx=(X*e[:,None]).T@(X*e[:,None])
        for l in range(1,L+1):
            g=(X[l:]*e[l:,None]).T@(X[:-l]*e[:-l,None]); Sx+=(1-l/(L+1))*(g+g.T)
    else:  # errores agrupados por episodio
        Sx=np.zeros((X.shape[1],)*2)
        for c in np.unique(cl):
            s=(X[cl==c]*e[cl==c,None]).sum(0); Sx+=np.outer(s,s)
    V=XtXi@Sx@XtXi; return b,b/np.sqrt(np.diag(V))
# ================= FASE 1 =================
rv=r2*252; Xh=pd.DataFrame({'d':rv,'w':rv.rolling(5).mean(),'m':rv.rolling(22).mean()})
fcH={h:pd.Series(np.nan,index=I) for h in H}
for h in H:
    y=rv.rolling(h).mean().shift(-h); beta=None
    for i in range(260,n):
        if beta is None or i%21==0:
            tr=pd.concat([Xh,y.rename('y')],axis=1).iloc[:i-h].dropna(); A_=np.c_[np.ones(len(tr)),tr[['d','w','m']].values]; beta=np.linalg.lstsq(A_,tr.y.values,rcond=None)[0]
        xv=Xh.iloc[i].values
        if not np.isnan(xv).any(): fcH[h].iloc[i]=max(beta@np.r_[1,xv],1e-4)
ew=pd.Series(rr,index=I).ewm(alpha=1-LAM,adjust=False).mean()
z=(r/np.sqrt(ew.shift(1))).replace([np.inf,-np.inf],np.nan)
def win_var(arr_r2_hist,N,sim):  # sim: paths×h retornos² futuros
    h=sim.shape[1]
    if h>=N: return sim[:,-N:].mean(1)*252
    return (arr_r2_hist[-(N-h):].sum()+sim.sum(1))/N*252
def w_of(v,tg): return np.minimum(CAP,tg/np.sqrt(v))
def cur_w(i):
    ws=[]
    for tg in TG:
        for N in WN: ws.append(w_of(rr[i-N+1:i+1].mean()*252,tg))
        ws.append(w_of(ew.iloc[i]*252,tg))
    return np.mean(ws)
Wagg=pd.Series([cur_w(i) if i>=60 else np.nan for i in range(n)],index=I)*100
grid=[i for i in range(n) if I[i]>=pd.Timestamp('2008-01-01') and I[i].dayofweek==4 and i+20<n]
rng=np.random.default_rng(1); NP=300
rows=[]
for i in grid:
    zs=z.iloc[300:i+1].dropna().values; zs=zs/np.sqrt((zs**2).mean())  # residuos estandarizados conocidos, varianza 1
    hist=rr[:i+1]; rec={'t':I[i],'W':Wagg.iloc[i]}
    for h in H:
        sd=fcH[h].iloc[i]/252
        # 1 original: exposición de la varianza esperada (misma ventana + h·σ̂²)
        ws_o=[];ws_m=[]
        sim=(rng.choice(zs,(NP,h))**2)*sd
        for tg in TG:
            for N in WN:
                vo=(hist[-(N-h):].sum()+min(h,N)*sd)/N*252 if N>h else sd*252
                ws_o.append(w_of(vo,tg)); ws_m.append(w_of(win_var(hist,N,sim),tg).mean())
            e0=ew.iloc[i]; vo=(LAM**h*e0+(1-LAM**h)*sd)*252; ws_o.append(w_of(vo,tg))
            ep=np.full(NP,e0)
            for k in range(h): ep=LAM*ep+(1-LAM)*sim[:,k]
            ws_m.append(w_of(ep*252,tg).mean())
        rec[f'orig{h}']=np.mean(ws_o)*100-rec['W']; rec[f'mc{h}']=np.mean(ws_m)*100-rec['W']
        rec[f'real{h}']=Wagg.iloc[i+h]-rec['W']
    rows.append(rec)
F=pd.DataFrame(rows).set_index('t')
# 3 previsión directa: regresión expansiva del cambio real sobre W, RV d/w/m, mc (purga h semanas)
for h in H:
    pr=pd.Series(np.nan,index=F.index); feats=pd.DataFrame({'W':F.W,'d':Xh.d.reindex(F.index),'w':Xh.w.reindex(F.index),'m':Xh.m.reindex(F.index)})
    for k in range(104,len(F)):
        tr=slice(0,k-int(np.ceil(h/5))-1); Xa=np.c_[np.ones(tr.stop),feats.iloc[tr].values]; b=np.linalg.lstsq(Xa,F[f'real{h}'].iloc[tr].values,rcond=None)[0]
        pr.iloc[k]=np.r_[1,feats.iloc[k].values]@b
    F[f'dir{h}']=pr; F[f'zero{h}']=0.0
E=F.loc['2010':]; rows=[]
for h in H:
    y=E[f'real{h}']
    for m_,lab in [('orig','1 Original'),('mc','2 Monte Carlo'),('dir','3 Directa'),('zero','4 Cero')]:
        p=E[f'{m_}{h}']; e=y-p
        rows.append({'h':h,'Método':lab,'Sesgo pp':(p-y).mean(),'MAE':e.abs().mean(),'RMSE':np.sqrt((e**2).mean()),'Corr':p.corr(y) if p.std()>0 else np.nan,'Dirección %':((np.sign(p)==np.sign(y)).mean()*100) if p.std()>0 else np.nan,'R² OOS vs cero %':(1-(e**2).sum()/(y**2).sum())*100})
A1=pd.DataFrame(rows); pd.set_option('display.width',250); P('== FASE 1: previsión del cambio de exposición (semanal, 2010-2026) =='); P(A1.round(2).to_string(index=False)); A1.round(3).to_csv(OUT+'m17_auditoria.csv',index=False)
# ¿predice retornos? mejor método por RMSE a 10 d, en estrés, con controles
cashS=cash.reindex(I)
def fwdret(a,h): return a.ac.shift(-h)/a.ao.shift(-1)-1-cashS.rolling(h).sum().shift(-h)
mom20=S.ac/S.ac.shift(20)-1; dd60=S.ac/S.ac.rolling(60).max()-1; rv20=np.sqrt(r2.rolling(20).mean()*252)
reb=S.ac/S.ac.rolling(10).min()-1; vrS=vr.reindex(I); vixS=vix.reindex(I)
stress=(vrS.rolling(20).max()>1.0)
ctrl=pd.DataFrame({'mom20':mom20,'dd60':dd60,'rv20':rv20,'vix':vixS,'vr':vrS,'reb10':reb})
best=A1[(A1.h==10)&(A1['Método']!='4 Cero')].sort_values('RMSE').iloc[0]['Método']; key={'1 Original':'orig','2 Monte Carlo':'mc','3 Directa':'dir'}[best]
P('Mejor previsión a 10 d por RMSE:',best)
for samp in ('estrés','todos'):
    d=pd.concat([fwdret(S,10).reindex(F.index).rename('y'),F[f'{key}10'].rename('dem'),ctrl.reindex(F.index)],axis=1).loc['2010':'2026-11'].dropna()
    if samp=='estrés': d=d[stress.reindex(d.index)]
    Z=(d.drop(columns='y')-d.drop(columns='y').mean())/d.drop(columns='y').std(); b,t=nw(d.y.values*100,Z.values,2)
    P(f'Retornos SPY 10 d ~ demanda {best} + controles ({samp}, semanal, N {len(d)}): β {b[1]:+.3f} t {t[1]:+.2f} p {pval(t[1]):.3f}')
    logt(fase=1,test=f'SPY10d~dem_{key}+ctrl {samp}',beta=b[1],t=t[1],p=pval(t[1]),N=len(d))
# ================= FASE 2: M18 UVC =================
P('\n== FASE 2: M18 UVC ==')
lv=np.log(vixS); y3=lv-lv.shift(3); R3=S.ac/S.ac.shift(3)-1
X3=pd.DataFrame({'R3':R3,'absR3':R3.abs(),'vix0':vixS.shift(3),'rv0':rv20.shift(3)})
yhat=pd.Series(np.nan,index=I); beta=None
for i in range(500,n):
    if beta is None or i%21==0:
        tr=pd.concat([X3,y3.rename('y')],axis=1).iloc[:i].dropna()  # y conocidos hasta t-1
        Xa=np.c_[np.ones(len(tr)),tr[list(X3)].values]; beta=np.linalg.lstsq(Xa,tr.y.values,rcond=None)[0]
    xv=X3.iloc[i].values
    if not np.isnan(xv).any(): yhat.iloc[i]=np.r_[1,xv]@beta
eps=y3-yhat; sig=eps.shift(1).rolling(252,min_periods=120).std()
UVC=-eps/sig
dvix3=vixS/vixS.shift(3)-1
P('R² del modelo de ΔlnVIX fuera de muestra: %.2f'%(1-((eps.loc['2008':])**2).sum()/((y3.loc['2008':]-y3.loc['2008':].mean())**2).sum()))
P('corr(UVC, ΔVIX 3d) = %.2f'%UVC.loc['2008':].corr(dvix3.loc['2008':]))
runs=(stress!=stress.shift()).cumsum(); ep_id=runs.where(stress)
def m18(asset,h,samp='estrés',extra=True,excl=None,data_only=False):
    cols={'y':fwdret(asset,h),'UVC':UVC,**ctrl}
    if extra: cols['dvix3']=dvix3
    d=pd.DataFrame(cols).loc['2008-06-01':'2026-11-30'].dropna()
    if samp=='estrés': d=d[stress.reindex(d.index)]
    if excl: d=d[~((d.index>=pd.Timestamp(excl[0]))&(d.index<=pd.Timestamp(excl[1])))]
    if data_only: return d
    xc=[c for c in d if c!='y']; Z=(d[xc]-d[xc].mean())/d[xc].std()
    b,t=nw(d.y.values*100,Z.values,h); bc,tc=nw(d.y.values*100,Z.values,h,cl=ep_id.reindex(d.index).values if samp=='estrés' else None)
    return d,Z,b,t,tc
tests=[]
for nm,a in [('SPY',S),('QQQ',yh('QQQ').reindex(I)),('IWM',yh('IWM').reindex(I))]:
    for h in H:
        for extra in (False,True):
            d,Z,b,t,tc=m18(a,h,extra=extra)
            tests.append({'Activo':nm,'h':h,'Controles':'base + ΔVIX 3d' if extra else 'base','Principal':nm=='SPY' and h==10 and not extra,'N':len(d),'β UVC (% por 1σ)':b[1],'t NW':t[1],'t por episodio':tc[1],'p NW':pval(t[1])})
            logt(fase=2,test=f'{nm}{h}d~UVC+{"base+dvix3" if extra else "base"} estrés',beta=b[1],t=t[1],p=pval(t[1]),N=len(d))
T2=pd.DataFrame(tests); pv=T2['p NW'].values; o=np.argsort(pv); m=len(pv); holm=np.empty(m)
acc=0
for k,i_ in enumerate(o): acc=max(acc,min(1,(m-k)*pv[i_])); holm[i_]=acc
T2['p Holm']=holm; P(T2.round(3).to_string(index=False)); T2.round(4).to_csv(OUT+'m18_contrastes.csv',index=False)
# principal: detalle
d,Z,b,t,tc=m18(S,10,extra=False)
P('\nPrincipal SPY 10 d estrés (base): β %.3f, t NW %.2f, t episodio %.2f, episodios %d'%(b[1],t[1],tc[1],ep_id.reindex(d.index).nunique()))
vif={c:1/(1-np.linalg.lstsq(np.c_[np.ones(len(Z)),Z.drop(columns=c).values],Z[c].values,rcond=None)[1][0]/((Z[c]-Z[c].mean())**2).sum()) for c in Z}
d2,Z2,_,_,_=m18(S,10,extra=True); vif2={c:1/(1-np.linalg.lstsq(np.c_[np.ones(len(Z2)),Z2.drop(columns=c).values],Z2[c].values,rcond=None)[1][0]/((Z2[c]-Z2[c].mean())**2).sum()) for c in Z2}
P('VIF base:',{k:round(v,1) for k,v in vif.items()}); P('VIF con ΔVIX3d:',{k:round(v,1) for k,v in vif2.items()})
# bootstrap por bloques del β
rng=np.random.default_rng(5); Yv=d.y.values*100; Zv=np.c_[np.ones(len(Z)),Z.values]; mm=len(d); blk=20; nb=mm//blk+1; bs=[]
for _ in range(1000):
    ix=(rng.integers(0,mm-blk,nb)[:,None]+np.arange(blk)).ravel()[:mm]; bs.append(np.linalg.lstsq(Zv[ix],Yv[ix],rcond=None)[0][1])
P('Bootstrap por bloques P(β≤0): %.3f'%(np.array(bs)<=0).mean())
# exclusión de crisis
crises={'2008-09':('2008-09-01','2009-06-30'),'2010':('2010-04-15','2010-08-31'),'2011':('2011-07-15','2011-12-31'),'2015-16':('2015-08-01','2016-03-31'),'2018':('2018-01-25','2018-12-31'),'2020':('2020-02-15','2020-07-31'),'2022':('2022-01-01','2022-12-31'),'2025':('2025-03-01','2025-06-30')}
ex=[]
for k,(a_,b_) in crises.items():
    dd_,ZZ,bb,tt,_=m18(S,10,extra=False,excl=(a_,b_)); ex.append({'Sin':k,'N':len(dd_),'β':bb[1],'t':tt[1]})
P('Exclusión de crisis:'); P(pd.DataFrame(ex).round(2).to_string(index=False)); pd.DataFrame(ex).round(3).to_csv(OUT+'m18_exclusion.csv',index=False)
# walk-forward: R² OOS incremental de añadir UVC a la base
pr=[];hm=[];ya=[]
for yy in range(2012,2027):
    trn=d[d.index<pd.Timestamp(f'{yy}-01-01')]; trn=trn.iloc[:-15] if len(trn)>15 else trn; tst=d[d.index.year==yy]
    if len(trn)<200 or len(tst)==0: continue
    xc=[c for c in d if c!='y']; xb=[c for c in xc if c!='UVC']; mu,sg=trn[xc].mean(),trn[xc].std()
    bf=np.linalg.lstsq(np.c_[np.ones(len(trn)),((trn[xc]-mu)/sg).values],trn.y.values,rcond=None)[0]; bb=np.linalg.lstsq(np.c_[np.ones(len(trn)),((trn[xb]-mu[xb])/sg[xb]).values],trn.y.values,rcond=None)[0]
    pr+=list(np.c_[np.ones(len(tst)),((tst[xc]-mu)/sg).values]@bf); hm+=list(np.c_[np.ones(len(tst)),((tst[xb]-mu[xb])/sg[xb]).values]@bb); ya+=list(tst.y.values)
pr,hm,ya=map(np.array,(pr,hm,ya)); P('Walk-forward R² OOS incremental (UVC sobre base): %.2f %%'%((1-((ya-pr)**2).sum()/((ya-hm)**2).sum())*100))
# quintiles de UVC en estrés
q=pd.qcut(d.UVC,5,labels=['Q1 VIX cae menos','Q2','Q3','Q4','Q5 VIX cae más']); P('SPY 10 d por quintil de UVC (estrés):',(d.y.groupby(q).mean()*100).round(2).to_dict())
# ================= FASE 3: M19 =================
P('\n== FASE 3: M19 nocturno vs intradía ==')
O,C=S.ao.values,S.ac.values
def decomp(ids,h=10):
    pre=[];on=[];intra=[]
    for i in ids:
        if i+h>=n: continue
        pre.append(O[i+1]/C[i]-1)                         # noche t→apertura t+1: no ejecutable
        on.append(sum(O[k]/C[k-1]-1 for k in range(i+2,i+h+1)))  # noches dentro de la tenencia
        intra.append(sum(C[k]/O[k]-1 for k in range(i+1,i+h+1)))
    return np.array(pre)*100,np.array(on)*100,np.array(intra)*100
m12=signal(S.ac,vixS,vrS,1.05,1.0).reindex(I).fillna(False); ev12=[i for i in dedup(list(np.flatnonzero(m12.values))) if I[i]>=pd.Timestamp('2008-01-02')]
dq=d.copy(); top=dq[dq.UVC>=dq.UVC.quantile(0.8)].index; idsU=dedup([I.get_loc(t_) for t_ in top],10)
base=[i for i in range(300,n-11)]; strs=[I.get_loc(t_) for t_ in d.index]
rows=[]
for lab,ids in [('M12 (16)',ev12),('UVC quintil alto en estrés (indep.)',idsU),('Todos los días de estrés',strs),('Cualquier día',base)]:
    a_,b_,c_=decomp(ids); tot=a_+b_+c_
    rows.append({'Grupo':lab,'N':len(a_),'Noche antes de ejecutar %':a_.mean(),'Noches en tenencia %':b_.mean(),'Intradía en tenencia %':c_.mean(),'Total cierre→cierre 10 d %':tot.mean(),'Parte no ejecutable %':a_.mean()/tot.mean()*100 if tot.mean()!=0 else np.nan})
T3=pd.DataFrame(rows); P(T3.round(2).to_string(index=False)); T3.round(3).to_csv(OUT+'m19_temporal.csv',index=False)
for r_ in rows: logt(fase=3,test='decomp '+r_['Grupo'],**{k:v for k,v in r_.items() if k!='Grupo'})
pd.DataFrame(LOG).to_csv(OUT+'m17_m19_registro_pruebas.csv',index=False)
pd.to_pickle({'F':F,'UVC':UVC,'d':d},'/tmp/vxs/m18.pkl')
