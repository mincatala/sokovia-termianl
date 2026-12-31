import sys;sys.path.insert(0,'/tmp/res')
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
from pp_pre import P0,mkcal
sr=lambda x:np.sqrt(252)*np.mean(x)/np.std(x) if np.std(x)>0 else 0.0
cal=mkcal(['NQ','ES'],pd.Timestamp('2006-01-05'),pd.Timestamp('2026-05-01'));n=len(cal)
def run(f,thr=0.2,sigm=958,entm=959,exitm=959,cb=1.8e-4,nf=1e-4,noroll=False,exit_next=None):
  O,H,L,C=[P0[f][k].reindex(cal).reindex(columns=range(570,960)) for k in ['Open','High','Low','Close']]
  Cf=C.ffill(axis=1);Ob=O.bfill(axis=1)
  Cs=Cf[sigm].values;HH=H.loc[:,570:sigm].max(1).values;LL=L.loc[:,570:sigm].min(1).values
  En=Ob[entm].values if entm<959 else O[959].fillna(Cf[958]).values
  Ex=(O[959].fillna(Cf[958]).values if exitm==959 else Ob[exitm].values)
  ibs=(Cs-LL)/(HH-LL);s=np.zeros(n);tr=[]
  roll=np.array([(d.month in (3,6,9,12)) and (8<=d.day<=16) for d in cal])
  for d in range(21,n-1):
    if ibs[d]<thr and not (noroll and roll[d]):
      r=Ex[d+1]/En[d]-1-cb-nf
      if not np.isnan(r):s[d+1]+=r;tr.append((d,r))
  return s,tr
base={f:run(f) for f in ['NQ','ES']}
def port(fn):
  a=fn('NQ');b=fn('ES');return (a[0]+b[0])/2,a[1],b[1]
p0,tn,te=port(lambda f:base[f])
print('BASE NQ+ES SR',round(sr(p0),2),'NQ',round(sr(base['NQ'][0]),2),'ES',round(sr(base['ES'][0]),2))
r=np.array([x[1] for x in tn]);print('NQ trades',len(r),'win',round((r>0).mean()*100,1),'avg bp',round(r.mean()*1e4,1),'avg win',round(r[r>0].mean()*1e4,1),'avg loss',round(r[r<0].mean()*1e4,1),'worst',round(r.min()*100,2),'time in mkt',round(len(r)/n*100,1),'%')
e=np.cumprod(1+p0);print('NQ+ES CAGR',round((e[-1]**(252/n)-1)*100,2),'maxDD',round((e/np.maximum.accumulate(e)-1).min()*100,1))
print('per year',{y:round(sr(p0[cal.year==y]),2) for y in range(2006,2027)})
tests={'sense setmana de venciment':lambda f:run(f,noroll=True),'cost 3,6 pb + 3 pb/nit':lambda f:run(f,cb=3.6e-4,nf=3e-4),
 'senyal 15:45, entrada 15:46':lambda f:run(f,sigm=944,entm=946),'senyal 15:30, entrada 15:31':lambda f:run(f,sigm=929,entm=931),
 'sortida 9:45 l\'endemà':lambda f:run(f,exitm=585),'sortida 12:00 l\'endemà':lambda f:run(f,exitm=720)}
for k,fn in tests.items():
  p,_,_=port(fn);print(k,round(sr(p),2),'| 06-15',round(sr(p[cal.year<2016]),2),'16-26',round(sr(p[cal.year>=2016]),2))
for thr in [0.1,0.15,0.2,0.25,0.3,0.4]:
  p,_,_=port(lambda f:run(f,thr=thr));print('IBS <',thr,round(sr(p),2),'16-26',round(sr(p[cal.year>=2016]),2))
pd.to_pickle({'p0':pd.Series(p0,index=cal),'NQ':pd.Series(base['NQ'][0],index=cal),'ES':pd.Series(base['ES'][0],index=cal),'tn':tn},'/tmp/mr/r1a.pkl')
# combination with Primera senyal (MNQ stop 1%) 2019-26 and Noise-free check
ps=pd.read_pickle('/tmp/ps2/stops.pkl')['stop 1%'];x=pd.Series(p0,index=cal).reindex(ps.index).fillna(0)
print('corr with Primera senyal',round(np.corrcoef(x,ps)[0,1],3),'SR PS',round(sr(ps),2),'SR R1a same period',round(sr(x),2))
for w in [0.5]:
  c=(ps/ps.std()+x/x.std())/2;print('combined equal risk SR',round(sr(c),2))
