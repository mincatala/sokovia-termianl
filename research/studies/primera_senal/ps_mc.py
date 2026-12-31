import pandas as pd,numpy as np
R=pd.read_pickle('/tmp/ps2/stops.pkl')
rng=np.random.default_rng(7)
def boot(x,n,paths=10000,b=5):
  st=rng.integers(len(x),size=(paths,(n+b-1)//b));idx=(st[:,:,None]+np.arange(b)).reshape(paths,-1)[:,:n]%len(x);return x[idx]
for nm in ['stop 1%','sin stop']:
  x=R[nm].values;f=x.mean()/x.var();print('====',nm,'Kelly completo',round(f,1),'x | medio Kelly',round(f/2,1),'x')
  for H,lab in [(252,'1 año'),(756,'3 años')]:
    B=boot(x,H)
    print(' ',lab)
    for L in [1,2,3,5,8,10,15,20]:
      e=np.cumprod(1+np.clip(L*B,-0.99,None),axis=1);fin=e[:,-1];dd=(e/np.maximum.accumulate(e,axis=1)-1).min(1)
      ruin=(np.clip(L*B,-1,None)<=-0.95).any(1).mean()
      print(f'   {L:2d}x final mediano {fin.mean()*0+np.median(fin):6.2f}x  CAGR med {100*(np.median(fin)**(252/H)-1):6.1f}%  p5 {np.quantile(fin,.05):5.2f}x  P(pierde) {100*(fin<1).mean():4.1f}%  P(DD>25%) {100*(dd<-.25).mean():4.1f}%  P(DD>50%) {100*(dd<-.5).mean():4.1f}%  DD mediano {100*np.median(dd):5.1f}%')
