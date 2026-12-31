import sys;sys.path.insert(0,'/tmp/res')
import warnings;warnings.filterwarnings('ignore')
from ps_sig import *
from statistics import NormalDist
N01=NormalDist()
prevs={f:prevclose2(f) for f in ['MNQ','MES']}
pd.to_pickle(prevs,'/tmp/ps2/prevs.pkl')
def trades(T,**kw):
  one,side,en,ex=build(T,1,0,prevs[T],**kw)
  m=side!=0
  r=pd.Series(np.where(m,side*(ex/en-1),0),index=cal)  # gross, fraction of notional
  return r,side
def nw(v,L=5):
  v=np.asarray(v);m=v.mean();u=v-m;n=len(v);s=u@u/n
  for l in range(1,L+1):s+=2*(1-l/(L+1))*(u[l:]@u[:-l])/n
  return m/np.sqrt(s/n)
sh=lambda r:np.sqrt(252)*r.mean()/r.std()
def rep(nm,r,side,cb):
  act=side!=0;net=r-cb*act;t=net[act]
  per={'19-22':net[:'2022'],'23-24':net['2023':'2024'],'25-26':net['2025':]}
  w=t[t>0];l=t[t<=0]
  print(f'{nm:30s} ops {act.sum():3d} win {100*(t>0).mean():.0f}% medio {t.mean()*1e4:+.1f}pb ganancia {w.mean()*1e4:+.0f} pérdida {l.mean()*1e4:+.0f} | SR {sh(net):.2f} ('+', '.join(f'{k} {sh(v):.2f}' for k,v in per.items())+f') t {nw(net.values):.2f}')
  return net
CB=1.8e-4
out={}
for T in ['MNQ','MES']:
  print('=====',T,'costes Hyperliquid 1,8 pb ida y vuelta')
  r,s=trades(T);out[T]=(r,s)
  rep('original',r,s,CB);rep('estrés 2,4 pb',r,s,2.4e-4)
  rep('sin costes',r,s,0)
  rl=r.where(s==1,0);rep('solo largos',rl,s.where(s==1,0),CB)
  rs=r.where(s==-1,0);rep('solo cortos',rs,s.where(s==-1,0),CB)
pd.to_pickle(out,'/tmp/ps2/trades.pkl')
# combo
r1,s1=out['MNQ'];r2,s2=out['MES']
c=(r1-CB*(s1!=0))/2+(r2-CB*(s2!=0))/2;print('MNQ+MES mitad y mitad SR',round(sh(c),2),'corr diaria',round(np.corrcoef(r1[(s1!=0)&(s2!=0)],r2[(s1!=0)&(s2!=0)])[0,1],2),'días ambos',((s1!=0)&(s2!=0)).sum())
