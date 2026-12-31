import sys;sys.path.insert(0,'/tmp/res')
import warnings;warnings.filterwarnings('ignore')
from ps_sig import *
prevs=pd.read_pickle('/tmp/ps2/prevs.pkl')
sh=lambda r:np.sqrt(252)*r.mean()/r.std()
def nw(v,L=5):
  v=np.asarray(v);m=v.mean();u=v-m;n=len(v);s=u@u/n
  for l in range(1,L+1):s+=2*(1-l/(L+1))*(u[l:]@u[:-l])/n
  return m/np.sqrt(s/n)
def g(delay=1,**kw):
  one,side,en,ex=build('MNQ',1,0,prevs['MNQ'],delay=delay,**kw);m=side!=0
  return pd.Series(np.where(m,side*(ex/en-1),0),index=cal),m
r,m=g();R=pd.read_pickle('/tmp/ps2/stops.pkl')
print('check',round(sh(r-1.8e-4*m),3))
for c in [0,1.8,2.4,3.6,5.0,7.5]:
  x=r-c*1e-4*m;print(f'coste {c} pb: SR {sh(x):.2f} 25-26 {sh(x["2025":]):.2f} anual 1x {100*((1+x).prod()**(252/len(x))-1):.1f}%')
for d in (2,3,5):
  rd,md=g(delay=d);x=rd-1.8e-4*md;print(f'retraso {d} min: SR {sh(x):.2f}')
for nm,x in {'original':r-1.8e-4*m,'stop 1%':R['stop 1%']}.items():
  e=(1+x).cumprod();dd=e/e.cummax()-1
  # longest underwater
  uw=(dd<0).astype(int);run=uw.groupby((uw==0).cumsum()).cumsum().max()
  t=x[m];print(nm,'n',m.sum(),'win',round(100*(t>0).mean(),1),'avg pb',round(t.mean()*1e4,1),'win avg',round(t[t>0].mean()*1e4,1),'loss avg',round(t[t<=0].mean()*1e4,1),'PF',round(t[t>0].sum()/-t[t<=0].sum(),2),'NW t',round(nw(x.values),2),'SR',round(sh(x),2),'CAGR 1x',round(100*(e.iloc[-1]**(252/len(x))-1),2),'DD',round(dd.min()*100,2),'max días bajo agua',run,
       'sin 5 mejores SR',round(sh(x.mask(x.rank(ascending=False)<=5,0)),2),'sin 2022',round(sh(x.where(x.index.year!=2022,0)),2))
  print('  por año',{y:round(sh(v),2) for y,v in x.groupby(x.index.year)},'ops/año',m.groupby(m.index.year).sum().to_dict())
  print('  hit por año',{y:round(100*(v[m.loc[v.index]]>0).mean()) for y,v in x.groupby(x.index.year)})
