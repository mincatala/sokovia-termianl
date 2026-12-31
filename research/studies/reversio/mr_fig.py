import sys;sys.path.insert(0,'/tmp/res')
import pandas as pd,numpy as np,json,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8})
exec(open('/tmp/res/mr_rep.py').read().split('rows=[]')[0])
R=pd.read_pickle('/tmp/mr/r1a.pkl');P=pd.read_pickle('/tmp/mr/rep.pkl');T=P['T']
# fresh data after the futures sample: cash indices May-Dec 2026
for sym,nm in [('%5ENDX','Nasdaq-100'),('%5EGSPC','S&P 500'),('%5EDJI','Dow'),('%5ERUT','Russell')]:
  s,tr,ret,ix=idx_r1a(sym);m=ix>='2026-05-02';t=[d for d in tr if m[d]]
  print(nm,'May-Dec 2026: trades',len(t),'mean bp',round(np.nanmean([ret[d+1] for d in t])*1e4-2.8,1),'SR',round(sr(s[m]),2))
p0=R['p0'];rng=np.random.default_rng(4);x=p0.values;n=252;Pn=10000
st=rng.integers(len(x),size=(Pn,(n+4)//5));B=x[((st[:,:,None]+np.arange(5)).reshape(Pn,-1)[:,:n])%len(x)]
for L in [1,2,3]:
  E=np.cumprod(1+L*B,axis=1);dd=(E/np.maximum.accumulate(E,axis=1)-1).min(1)
  print(L,'x med',round((np.median(E[:,-1])-1)*100,1),'p5',round((np.quantile(E[:,-1],.05)-1)*100,1),'P(loss)',round((E[:,-1]<1).mean()*100,1),'P(DD>25)',round((dd<-.25).mean()*100,1))
print('worst days portfolio',p0.nsmallest(3).round(4).to_dict())
fig,ax=plt.subplots(1,2,figsize=(11,3.6),dpi=170,gridspec_kw={'width_ratios':[1.4,1]})
a=ax[0]
for s,col,lab in [(R['NQ'],'#1f6feb','NQ'),(R['ES'],'#16a34a','ES'),(p0,'#111','cartera NQ+ES')]:
  a.plot(1000*(1+s).cumprod(),color=col,lw=1.1 if lab!='cartera NQ+ES' else 1.6,label=lab)
a.set_yscale('log');a.set_yticks([1000,2000,4000,8000]);a.set_yticklabels(['1.000','2.000','4.000','8.000']);a.minorticks_off();a.grid(alpha=.25);a.legend(frameon=False,fontsize=7.5)
a.set_title('Compra si tanca al 20 % inferior del rang · 1.000 USD a 1x, nets (1,8 pb + 1 pb/nit)',fontsize=8.5,loc='left')
b=ax[1];T2=T.copy();T2['m']=T2.mercat.str.replace(' futur',' (futur)')
order=T2.sort_values('sr_06_26');cols=['#1f6feb' if any(k in m for k in ['YM','RTY','Dow','Russell']) else ('#c0392b' if v<0 else '#9aa5b1') for m,v in zip(order.m,order.sr_06_26)]
b.barh(order.m,order.sr_06_26,color=cols);b.axvline(0,color='#333',lw=.7);b.grid(axis='x',alpha=.25)
b.set_title('Rèplica amb la regla congelada · Sharpe 2006–26',fontsize=8.5,loc='left');b.tick_params(axis='y',labelsize=7)
plt.tight_layout();plt.savefig('/tmp/mr/f_r1a.png')
