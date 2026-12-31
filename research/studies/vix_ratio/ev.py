import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
S=pd.read_pickle('/tmp/vxs/state.pkl'); df=S['df']; OUT='/mnt/project-files/vix-ratio/'
d=df.loc['2008-01-01':].copy(); vr=d.vr
# entrada en la apertura siguiente, salida al cierre t+h
O=d.O.values; C=d.C.values; n=len(d)
def fwd(i,h):
    if i+h>=n: return None
    r=C[i+h]/O[i+1]-1; path=C[i+1:i+h+1]/O[i+1]-1; return r,path.min()
up1=(vr>1)&(vr.shift(1)<=1); up11=(vr>1.10)&(vr.shift(1)<=1.10)
# vuelve bajo 1 / 0.95 tras haber estado por encima de 1 en los últimos 20 días
was1=(vr>1).rolling(20).max().shift(1)>0
dn1=(vr<1)&(vr.shift(1)>=1)&was1; dn95=(vr<0.95)&(vr.shift(1)>=0.95)&was1
cimp=(d.baa-d.baa.shift(10))<0
norm_c=dn1&cimp; norm_nc=dn1&~cimp
evs={'Ratio supera 1':up1,'Ratio supera 1,10':up11,'Ratio vuelve bajo 1':dn1,'Ratio vuelve bajo 0,95':dn95,'Vuelve bajo 1 + crédito mejora':norm_c,'Vuelve bajo 1 + crédito empeora':norm_nc}
def dedup(m,gap=20):
    idx=np.flatnonzero(m.values); out=[];last=-10**9
    for i in idx:
        if i-last>=gap: out.append(i); last=i
    return out
rows=[]
for name,m in list(evs.items())+[('Cualquier día (base)',pd.Series(True,index=d.index))]:
    ids=dedup(m,20) if 'base' not in name else list(range(0,n,1))
    ids=[i for i in ids if d.index[i]>=pd.Timestamp('2008-01-02')]
    row={'Evento':name,'N':len(ids)}
    for h in (5,10,20,60):
        v=[fwd(i,h) for i in ids]; v=[x for x in v if x]; r=np.array([x[0] for x in v]); dd=np.array([x[1] for x in v])
        row[f'{h}d media']=r.mean()*100; row[f'{h}d mediana']=np.median(r)*100; row[f'{h}d P(sube)']=(r>0).mean()*100
        row[f'{h}d p10']=np.percentile(r,10)*100; row[f'{h}d peor caída']=np.median(dd)*100 if 'base' in name else dd.min()*100
    rows.append(row)
E=pd.DataFrame(rows).set_index('Evento')
pd.set_option('display.width',250)
for h in (5,10,20,60): print(E[['N']+[c for c in E.columns if c.startswith(f'{h}d')]].round(2).to_string(),'\n')
E.round(2).to_csv(OUT+'eventos.csv')
