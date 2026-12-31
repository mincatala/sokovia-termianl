import sys;sys.path.insert(0,'/tmp/res')
import warnings;warnings.filterwarnings('ignore')
from ps_sig import *
import itertools
prevs=pd.read_pickle('/tmp/ps2/prevs.pkl');CB=1.8e-4
sh=lambda r:np.sqrt(252)*r.mean()/r.std()
def net(T,**kw):
  one,side,en,ex=build(T,1,0,prevs[T],**kw);m=side!=0
  return pd.Series(np.where(m,side*(ex/en-1)-CB,0),index=cal),m.sum()
base,_=net('MNQ');print('base check',round(sh(base),3))
rows=[]
for look,wick,k,ce,ex in itertools.product([10,15,20,30,40],[0.3,0.4,0.5],[0.8,1.0,1.2],[660,780,900],[929,959]):
  r,n=net('MNQ',look=look,wick=wick,k=k,chk_end=ce,exitm=ex,minobs=min(15,look))
  rows.append(dict(look=look,wick=wick,k=k,fin=ce,salida=ex,n=n,SR=sh(r),SR_19_22=sh(r[:'2022']),SR_23_24=sh(r['2023':'2024']),SR_25_26=sh(r['2025':])))
G=pd.DataFrame(rows);G.to_csv('/tmp/ps2/grid.csv',index=False)
print('configs',len(G),'SR mediana',G.SR.median().round(2),'p10',G.SR.quantile(.1).round(2),'p90',G.SR.quantile(.9).round(2),'% >0',(G.SR>0).mean().round(2),'std',G.SR.std().round(3))
for c in ['look','wick','k','fin','salida']:print(c,G.groupby(c).SR.median().round(2).to_dict())
print('reciente 25-26 SR mediana',G.SR_25_26.median().round(2),'% >0',(G.SR_25_26>0).mean().round(2))
for nm,kw in {'sin filtro 4 índices':dict(idx=False),'sin filtro gap':dict(gapf=False),'sin ninguno':dict(idx=False,gapf=False),'sin pata corta':dict(short=False)}.items():
  r,n=net('MNQ',**kw);print(f'{nm:22s} n {n} SR {sh(r):.2f} | 19-22 {sh(r[:"2022"]):.2f} 23-24 {sh(r["2023":"2024"]):.2f} 25-26 {sh(r["2025":]):.2f}')
