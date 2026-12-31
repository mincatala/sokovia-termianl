import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from math import erf,sqrt
exec(open('/tmp/vxs/m14.py').read().split("# --- proxy normalizado")[0])
OUT='/mnt/project-files/vix-ratio/'
vr=vix/vx3
S=spy.loc['2005-01-01':'2026-12-30'].copy(); I=S.index; n=len(I)
r=np.log(S.ac).diff().fillna(0); r2=r**2
# ---- HAR expansivo: varianza diaria esperada próximas 22 sesiones (solo info hasta t) ----
rv=r2*252; X=pd.DataFrame({'d':rv,'w':rv.rolling(5).mean(),'m':rv.rolling(22).mean()}); y=rv.rolling(21).mean().shift(-21)
fc=pd.Series(np.nan,index=I); beta=None
for i in range(260,n):
    if beta is None or i%21==0:
        tr=pd.concat([X,y.rename('y')],axis=1).iloc[:i-21].dropna(); A_=np.c_[np.ones(len(tr)),tr[['d','w','m']].values]; beta=np.linalg.lstsq(A_,tr.y.values,rcond=None)[0]
    xv=X.iloc[i].values
    if not np.isnan(xv).any(): fc.iloc[i]=max(beta@np.r_[1,xv],1e-4)
sd2=fc/252  # varianza diaria prevista
# ---- fondos de control de volatilidad ----
TG=[0.08,0.10,0.12,0.15]; WN=[10,20,40,60]; H=[5,10,20]; CAP=1.5; LAM=0.94
rr=r2.values
def proj_window(N,h):
    # σ²(t+h) = (suma de los N-h retornos² más recientes conocidos + h·σ̂²)/N
    s=pd.Series(rr,index=I).rolling(N-h).sum() if N>h else pd.Series(0.0,index=I)
    k=min(h,N); return (s+k*sd2)/N*252
cur={};proj={h:{} for h in H};real={h:{} for h in H}
for N in WN:
    v=pd.Series(rr,index=I).rolling(N).mean()*252
    cur[N]=v
    for h in H: proj[h][N]=proj_window(N,h)
ew=pd.Series(rr,index=I).ewm(alpha=1-LAM,adjust=False).mean()
cur['EW']=ew*252
for h in H: proj[h]['EW']=(LAM**h*ew+(1-LAM**h)*sd2)*252
def w_of(var,tg): return np.minimum(CAP,tg/np.sqrt(var))
Wc=pd.DataFrame({f'{tg}_{k}':w_of(cur[k],tg) for tg in TG for k in cur})
Dem={h:pd.DataFrame({f'{tg}_{k}':w_of(proj[h][k],tg)-w_of(cur[k],tg) for tg in TG for k in cur}).mean(axis=1)*100 for h in H}
Wagg=Wc.mean(axis=1)*100
Real={h:(Wagg.shift(-h)-Wagg) for h in H}
P('Fondos simulados:',Wc.shape[1])
for h in H:
    c=pd.concat([Dem[h],Real[h]],axis=1).loc['2008':].dropna(); P('Demanda proyectada vs realizada h=%d: corr %.2f'%(h,c.corr().iloc[0,1]))
# ---- variables y controles ----
def ad(s): return s.reindex(I)
assets={'SPY':S,'QQQ':yh('QQQ').reindex(I),'IWM':yh('IWM').reindex(I)}
cashS=cash.reindex(I)
mom20=S.ac/S.ac.shift(20)-1; dd60=S.ac/S.ac.rolling(60).max()-1; rv20=np.sqrt(r2.rolling(20).mean()*252)
reb=S.ac/S.ac.rolling(10).min()-1; vrS=ad(vr)
stress=(vrS.rolling(20).max()>1.0)
vvix=ad(al(cboe('VVIX','VVIX'))); skew=ad(al(cboe('SKEW','SKEW'))); v9=ad(al(cboe('VIX9D','CLOSE'))); vixS=ad(vix)
def fwdret(a,h): return a.ac.shift(-h)/a.ao.shift(-1)-1-cashS.rolling(h).sum().shift(-h)
def nw(y,X,L):
    X=np.c_[np.ones(len(X)),X]; b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b
    XtXi=np.linalg.inv(X.T@X); Sx=(X*e[:,None]).T@(X*e[:,None])
    for l in range(1,L+1):
        g=(X[l:]*e[l:,None]).T@(X[:-l]*e[:-l,None]); Sx+=(1-l/(L+1))*(g+g.T)
    V=XtXi@Sx@XtXi; return b,b/np.sqrt(np.diag(V))
def pval(t): return 2*(1-0.5*(1+erf(abs(t)/sqrt(2))))
ctrl=pd.DataFrame({'mom20':mom20,'dd60':dd60,'rv20':rv20,'vr':vrS,'reb10':reb})
rows=[]; tests=[]
for nm,a in assets.items():
    for h in H:
        for samp in ('todos','estrés'):
            d=pd.concat([fwdret(a,h).rename('y'),Dem[h].rename('dem'),ctrl],axis=1).loc['2008-03-01':'2026-11-30'].dropna()
            if samp=='estrés': d=d[stress.reindex(d.index)]
            Z=(d[['dem']+list(ctrl)]-d[['dem']+list(ctrl)].mean())/d[['dem']+list(ctrl)].std()
            b,t=nw(d.y.values*100,Z.values,h)
            b0,t0=nw(d.y.values*100,Z[['dem']].values,h)
            # bootstrap por bloques del coeficiente de demanda (con controles)
            rng=np.random.default_rng(h); m=len(d); blk=max(h,20); nb=m//blk+1; bs=[]
            Yv=d.y.values*100; Zv=np.c_[np.ones(m),Z.values]
            for _ in range(400):
                ix=(rng.integers(0,m-blk,nb)[:,None]+np.arange(blk)).ravel()[:m]
                bs.append(np.linalg.lstsq(Zv[ix],Yv[ix],rcond=None)[0][1])
            bs=np.array(bs)
            # walk-forward: R² fuera de muestra desde 2014 frente a la media histórica (expansivo, purgado h)
            pr=[];hm=[];ya=[]
            dates=d.index; yrs=sorted(set(dates.year))
            for yy in [x for x in yrs if x>=2014]:
                trn=d[dates<pd.Timestamp(f'{yy}-01-01')-pd.Timedelta(days=int(h*1.5))]; tst=d[dates.year==yy]
                if len(trn)<200 or len(tst)==0: continue
                mu,sg=trn[['dem']+list(ctrl)].mean(),trn[['dem']+list(ctrl)].std()
                Xt=np.c_[np.ones(len(trn)),((trn[['dem']+list(ctrl)]-mu)/sg).values]; bb=np.linalg.lstsq(Xt,trn.y.values,rcond=None)[0]
                Xc=np.c_[np.ones(len(trn)),((trn[list(ctrl)]-mu[list(ctrl)])/sg[list(ctrl)]).values]; bc=np.linalg.lstsq(Xc,trn.y.values,rcond=None)[0]
                pr+=list(np.c_[np.ones(len(tst)),((tst[['dem']+list(ctrl)]-mu)/sg).values]@bb); hm+=list(np.c_[np.ones(len(tst)),((tst[list(ctrl)]-mu[list(ctrl)])/sg[list(ctrl)]).values]@bc); ya+=list(tst.y.values)
            pr,hm,ya=map(np.array,(pr,hm,ya))
            r2inc=1-((ya-pr)**2).sum()/((ya-hm)**2).sum()  # ganancia incremental de añadir la demanda a los controles
            rows.append({'Activo':nm,'h':h,'Muestra':samp,'N':len(d),'β demanda sola':b0[1],'t sola':t0[1],'β con controles':b[1],'t NW':t[1],'p':pval(t[1]),'boot P(β≤0)':(bs<=0).mean(),'R² OOS incremental %':r2inc*100})
R=pd.DataFrame(rows)
# corrección múltiple (Holm sobre 18 contrastes con controles) y BH
pv=R.p.values; o=np.argsort(pv); m=len(pv); holm=np.empty(m); bh=np.empty(m)
for k,i in enumerate(o): holm[i]=min(1,(m-k)*pv[i])
holm=np.maximum.accumulate(holm[o])[np.argsort(o)]
ranks=np.empty(m); ranks[o]=np.arange(1,m+1); bh=np.minimum(1,pv*m/ranks); bh=np.minimum.accumulate(bh[o][::-1])[::-1][np.argsort(o)]
R['p Holm']=holm; R['q BH']=bh
pd.set_option('display.width',260); P('\nβ = % de retorno por 1 desviación típica de demanda proyectada'); P(R.round(3).to_string(index=False)); R.round(4).to_csv(OUT+'m17_regresiones.csv',index=False)
# ---- controles emparejados en días de estrés ----
P('\n== Emparejado (estrés): terciles de demanda residual tras controles, SPY/IWM 10 d ==')
for nm in ('SPY','IWM'):
    d=pd.concat([fwdret(assets[nm],10).rename('y'),Dem[10].rename('dem'),ctrl],axis=1).loc['2008-03-01':'2026-11-30'].dropna(); d=d[stress.reindex(d.index)]
    Xc=np.c_[np.ones(len(d)),((d[list(ctrl)]-d[list(ctrl)].mean())/d[list(ctrl)].std()).values]
    res_=d.dem.values-Xc@np.linalg.lstsq(Xc,d.dem.values,rcond=None)[0]; ry=d.y.values-Xc@np.linalg.lstsq(Xc,d.y.values,rcond=None)[0]
    q=pd.qcut(res_,3,labels=['baja','media','alta'])
    g=pd.DataFrame({'q':q,'y':d.y.values*100,'ry':ry*100}).groupby('q').agg(N=('y','size'),ret10=('y','mean'),resid10=('ry','mean'))
    P(nm); P(g.round(2).to_string())
# ---- M16 A: compresión de volatilidad ----
P('\n== M16 A: compresión de volatilidad en días de estrés, con controles (rebote 3 d y 10 d) ==')
VA=pd.DataFrame({'ΔVIX 3d':vixS/vixS.shift(3)-1,'ΔVVIX 5d':vvix/vvix.shift(5)-1,'VIX/VIX3M':vrS,'VIX9D/VIX':v9/vixS,'VIX−RV20':vixS-rv20*100,'ΔSKEW 5d':skew-skew.shift(5),'SPY 3d':S.ac/S.ac.shift(3)-1,'rebote 10d':reb})
rows=[]
for nm in ('SPY','IWM'):
    for h in (5,10,20):
        d=pd.concat([fwdret(assets[nm],h).rename('y'),VA],axis=1).loc['2011-02-01':'2026-11-30'].dropna(); d=d[stress.reindex(d.index)]
        Z=(d[list(VA)]-d[list(VA)].mean())/d[list(VA)].std(); b,t=nw(d.y.values*100,Z.values,h)
        row={'Activo':nm,'h':h,'N':len(d)}
        for k,c in enumerate(VA): row[c]=f'{b[k+1]:+.2f} ({t[k+1]:+.1f})'
        rows.append(row)
VAR=pd.DataFrame(rows); P(VAR.to_string(index=False)); VAR.to_csv(OUT+'m16a_vanna.csv',index=False)
# ---- diagnóstico M12 ----
m=signal(S.ac,vixS,vrS,1.05,1.0).reindex(I).fillna(False)
ev=[i for i in dedup(list(np.flatnonzero(m.values))) if I[i]>=pd.Timestamp('2008-01-02')]
dg=pd.DataFrame({'fecha':[I[i].date() for i in ev],'exposición agregada %':[Wagg.iloc[i] for i in ev],'demanda proy. 10 d pp':[Dem[10].iloc[i] for i in ev],'demanda proy. 20 d pp':[Dem[20].iloc[i] for i in ev],'demanda real 10 d pp':[Real[10].iloc[i] for i in ev],'SPY 10 d exc %':[fwdret(S,10).iloc[i]*100 for i in ev]})
P('\n== Diagnóstico 16 eventos M12 =='); P(dg.round(2).to_string(index=False))
allp=Dem[10].loc['2008':]; sp=Dem[10][stress].loc['2008':]
P('Percentil de la demanda 10 d en eventos M12: mediana %.0f (todos los días) / %.0f (días de estrés)'%(np.median([(allp<x).mean()*100 for x in dg['demanda proy. 10 d pp']]),np.median([(sp<x).mean()*100 for x in dg['demanda proy. 10 d pp']])))
dg.round(3).to_csv(OUT+'m17_eventos_m12.csv',index=False)
pd.to_pickle({'Wagg':Wagg,'Dem':Dem,'Real':Real,'ev':[I[i] for i in ev],'spy':S.ac,'f10':fwdret(S,10)},'/tmp/vxs/m17.pkl')
