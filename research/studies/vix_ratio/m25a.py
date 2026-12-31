import json,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
exec(open('/tmp/vxs/m14.py').read().split("# --- proxy normalizado")[0])
OUT='/mnt/project-files/vix-ratio/'
def ohlc(t):
    r=json.load(open(D+t+'.json'))['chart']['result'][0]; q=r['indicators']['quote'][0]; i=pd.to_datetime(r['timestamp'],unit='s').normalize()
    d=pd.DataFrame({'o':q['open'],'h':q['high'],'l':q['low'],'c':q['close'],'ac':r['indicators']['adjclose'][0]['adjclose']},index=i); d=d[~d.index.duplicated()].dropna()
    k=d.ac/d.c; return pd.DataFrame({'O':d.o*k,'H':d.h*k,'L':d.l*k,'C':d.ac})
I=yh('spy').loc['2005-01-01':'2026-12-30'].index
PX={a:ohlc(t).reindex(I) for a,t in [('ES','spy'),('NQ','QQQ'),('RTY','IWM')]}
IV={'ES':al(fred('VIXCLS')).reindex(I),'NQ':al(fred('VXNCLS')).reindex(I),'RTY':al(fred('RVXCLS')).reindex(I)}
H=10
FC={}
rows=[]
for a in PX:
    r=np.log(PX[a].C).diff(); v=r**2*252
    y=v.rolling(H).mean().shift(-H)          # varianza realizada futura (anualizada) t+1..t+10
    X=pd.DataFrame({'d':np.log(v.rolling(1).mean()+1e-8),'w':np.log(v.rolling(5).mean()),'m':np.log(v.rolling(22).mean()),'iv':np.log((IV[a]/100)**2)})
    ly=np.log(y)
    pers=v.rolling(20).mean(); ewm=(r**2).ewm(alpha=0.06,adjust=False).mean()*252
    preds={'Persistencia RV20':pers,'EWMA':ewm}
    for nm,cols in [('HAR',['d','w','m']),('HAR + IV',['d','w','m','iv']),('Solo IV',['iv'])]:
        p=pd.Series(np.nan,index=I); b=None; resv=None
        for i in range(260,len(I)):
            if b is None or i%21==0:
                tr=pd.concat([X[cols],ly.rename('y')],axis=1).iloc[:i-H].dropna(); A_=np.c_[np.ones(len(tr)),tr[cols].values]; b=np.linalg.lstsq(A_,tr.y.values,rcond=None)[0]; resv=np.var(tr.y.values-A_@b)
            xv=X[cols].iloc[i].values
            if not np.isnan(xv).any(): p.iloc[i]=np.exp(np.r_[1,xv]@b+0.5*resv)
        preds[nm]=p
    FC[a]=preds
    for per,(x0,x1) in {'2011-2026':('2011','2026-11'),'2011-2018':('2011','2018'),'2019-2026':('2019','2026-11')}.items():
        for ov in ('solapado','sin solape'):
            idx=y.loc[x0:x1].dropna().index
            if ov=='sin solape': idx=idx[::H]
            yy=y[idx]; base=None
            for nm,p in preds.items():
                pp=p[idx]; m=pp.notna(); yv,pv_=yy[m].values,pp[m].values
                q=np.mean(yv/pv_-np.log(yv/pv_)-1)
                e=np.sqrt(yv)*100-np.sqrt(pv_)*100
                rows.append({'Activo':a,'Periodo':per,'Muestra':ov,'Modelo':nm,'QLIKE':q,'MAE vol pts':np.abs(e).mean(),'RMSE vol pts':np.sqrt((e**2).mean()),'R² log':1-((np.log(yv)-np.log(pv_))**2).sum()/((np.log(yv)-np.log(yv).mean())**2).sum()})
R=pd.DataFrame(rows)
for a in PX:
    t=R[(R.Activo==a)&(R.Muestra=='sin solape')].pivot_table(index='Modelo',columns='Periodo',values=['QLIKE','R² log'])
    print(a); print(t.round(3).to_string())
R.round(4).to_csv(OUT+'m25_auditoria_absoluta.csv',index=False)
# incremental IV sobre HAR: Diebold-Mariano en QLIKE sin solape
from math import erf,sqrt
print('\nDM (QLIKE, sin solape, 2011-2026): HAR+IV vs HAR; negativo = HAR+IV mejor')
for a in PX:
    r=np.log(PX[a].C).diff(); y=(r**2*252).rolling(H).mean().shift(-H)
    for per,(x0,x1) in {'2011-2026':('2011','2026-11'),'2011-2018':('2011','2018'),'2019-2026':('2019','2026-11')}.items():
        idx=y.loc[x0:x1].dropna().index[::H]; yv=y[idx]
        l1=yv/FC[a]['HAR + IV'][idx]-np.log(yv/FC[a]['HAR + IV'][idx])-1; l0=yv/FC[a]['HAR'][idx]-np.log(yv/FC[a]['HAR'][idx])-1
        dd=(l1-l0).dropna(); t=dd.mean()/(dd.std()/np.sqrt(len(dd))); print(f'  {a} {per}: Δ {dd.mean():+.4f}  t {t:+.2f}  p {2*(1-0.5*(1+erf(abs(t)/sqrt(2)))):.4f}')
# relativa: log(RVa/RVb) futura, HAR diferencia vs + ln(IVa/IVb); sin solape
print('\nVolatilidad relativa futura (sin solape, R² log OOS de 2011-2026):')
for a,b in [('NQ','ES'),('RTY','ES'),('NQ','RTY')]:
    ya=(np.log(PX[a].C).diff()**2).rolling(H).mean().shift(-H); yb=(np.log(PX[b].C).diff()**2).rolling(H).mean().shift(-H)
    yr=0.5*np.log(ya/yb)
    idx=yr.loc['2011':'2026-11'].dropna().index[::H]
    for nm in ['Persistencia RV20','HAR','HAR + IV']:
        pr=0.5*np.log(FC[a][nm]/FC[b][nm])[idx]; m=pr.notna(); e=yr[idx][m]-pr[m]
        print(f'  {a}/{b} {nm:18s} R² {1-(e**2).sum()/((yr[idx][m]-yr[idx][m].mean())**2).sum():.3f}  MAE {e.abs().mean():.3f}')
pd.to_pickle({'FC':FC,'PX':PX,'IV':IV},'/tmp/vxs/m25fc.pkl')
