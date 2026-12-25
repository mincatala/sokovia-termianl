import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polyupdown as P
import pandas as pd, numpy as np
S=P.spot1s('ETH',[f'2026-{k:02d}' for k in range(8,13)]); t,c,_,_=S
W=P.window_frame('ETH',S); W=W[W.start>='2026-08-10']
cs=np.r_[0,np.cumsum(c)]
def twap(ts,L=60,off=0):
    ts=ts+off; i,j=np.searchsorted(t,ts,'right'),np.searchsorted(t,ts-L,'right'); return (cs[i]-cs[j])/np.maximum(i-j,1)
def at(ts): i=np.searchsorted(t,ts,'right')-1; return c[i]
y=np.log(W.final/W.ptb)
print('final==next ptb?', np.mean(np.isclose(W.final.values[:-1],W.ptb.values[1:],rtol=1e-9)), ' ptb==prev final rel diff median', np.median(np.abs(W.ptb.values[1:]/W.final.values[:-1]-1)))
for nm,f0,f1 in (('spot',at(W.t0.values),at(W.t0.values+300)),)+tuple((f'twap{L} off{o}',twap(W.t0.values,L,o),twap(W.t0.values+300,L,o)) for L in (30,60,120) for o in (-30,0,30)):
    x=np.log(f1/f0); ok=np.isfinite(x)&np.isfinite(y)
    print('%-16s corr %.4f  sign agree %.4f  resid sd %.2f bp'%(nm,np.corrcoef(x[ok],y[ok])[0,1],np.mean((x[ok]>=0)==(y[ok]>=0)),1e4*np.std(y[ok]-x[ok])))
