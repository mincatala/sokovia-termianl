import sys;sys.path.insert(0,'/tmp/imp')
import var,pandas as pd,numpy as np
A=var.A;CB=1.8e-4
def dr(t,mult=None):
  lev=np.where(t.lado==1,2,1);m=1 if mult is None else mult
  r=t.peso.values*lev*m*(t.lado*(t.salida/t.entrada-1)-CB);return pd.Series(np.asarray(r),index=t.fecha).groupby(level=0).sum().reindex(A.index,fill_value=0)
T=pd.read_pickle('/tmp/fp/T.pkl');b=dr(T)
sh=lambda r:round(float(np.sqrt(252)*r.mean()/r.std()),2)
# NR4: prior day RTH range (H-L) is smallest of last 4
x=pd.read_pickle('nq1m.pkl');x['d']=x.index.tz_localize(None).normalize();x['m']=x.index.hour*60+x.index.minute
r=x[(x.m>=570)&(x.m<960)].groupby('d').agg(h=('high','max'),l=('low','min'));rg=(r.h-r.l)
nr4=(rg==rg.rolling(4).min()).astype(float).shift().reindex(A.index).fillna(0).astype(bool)
print('NR4 días %',round(nr4.mean()*100),'bp/día NR4',round(b[nr4].mean()*1e4,1),'resto',round(b[~nr4].mean()*1e4,1))
for per,(a,z) in {'15-21':('2015','2021'),'22-25':('2022','2025')}.items():
  bb=b[a:z];n=nr4[a:z];print(per,'NR4 bp',round(bb[n].mean()*1e4,1),'resto',round(bb[~n].mean()*1e4,1))
dow=b.groupby(b.index.dayofweek).mean()*1e4;print('día semana bp',dow.round(1).to_dict())
for per,(a,z) in {'15-21':('2015','2021'),'22-25':('2022','2025')}.items():
  bb=b[a:z];print(per,(bb.groupby(bb.index.dayofweek).mean()*1e4).round(1).to_dict())
for k in [1.0,1.2,1.5]:
  t=var.trades(k=k,side='B');rr=dr(t);print('k',k,sh(rr[:'2021']),sh(rr['2022':]),len(t))
