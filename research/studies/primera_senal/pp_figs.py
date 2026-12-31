import sys;sys.path.insert(0,'/tmp/res')
import warnings;warnings.filterwarnings('ignore')
import pandas as pd,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8})
R=pd.read_pickle('/tmp/ps2/stops.pkl');T=pd.read_pickle('/tmp/ps2/trades.pkl');M=pd.read_pickle('/tmp/ps2/gridM.pkl');WF=pd.read_pickle('/tmp/ps2/wf.pkl');logits,deg=pd.read_pickle('/tmp/ps2/pbo.pkl')
r2,s2=T['MES'];mes=r2-1.8e-4*(s2!=0);orig=R['sin stop'];stp=R['stop 1%']
sh=lambda r:np.sqrt(252)*r.mean()/r.std()
# F1
fig=plt.figure(figsize=(11,4.4),dpi=170);gs=fig.add_gridspec(2,2,width_ratios=[1.6,1],height_ratios=[2.2,1])
a=fig.add_subplot(gs[0,0]);b=fig.add_subplot(gs[1,0],sharex=a);c=fig.add_subplot(gs[:,1])
for x,col,lab in [(orig,'#a25a34','MNQ · regla original'),(stp,'#1f6feb','MNQ · stop 1 %'),(mes,'#9aa5b1','MES (S&P 500) · mateixa regla')]:
  e=1000*(1+x).cumprod();a.plot(e,color=col,lw=1.4,label=lab);b.plot(100*(e/e.cummax()-1),color=col,lw=1)
for ax in (a,b):ax.axvspan(pd.Timestamp('2025-01-01'),R.index[-1],color='#eef2f7');ax.grid(alpha=.25)
a.set_title('Capital amb 1.000 USD, 1x, costos Hyperliquid (1,8 pb)',fontsize=9,loc='left');a.legend(frameon=False,fontsize=7.5);b.set_ylabel('caiguda %')
a.text(pd.Timestamp('2025-02-01'),a.get_ylim()[1]*0.985,'2025–26',fontsize=7,va='top',color='#556')
yrs=sorted(set(orig.index.year));w=.38;xx=np.arange(len(yrs))
c.bar(xx-w/2,[sh(orig[str(y)]) for y in yrs],w,color='#a25a34',label='original');c.bar(xx+w/2,[sh(stp[str(y)]) for y in yrs],w,color='#1f6feb',label='stop 1 %')
c.axhline(0,color='#333',lw=.7);c.set_xticks(xx,[("'"+str(y)[2:]+('*' if y in (2019,2026) else '')) for y in yrs]);c.set_title('Sharpe per any',fontsize=9,loc='left');c.legend(frameon=False,fontsize=7.5);c.grid(axis='y',alpha=.25)
c.text(0,-.9,'* any parcial',fontsize=6.5,color='#556')
plt.tight_layout();plt.savefig('/tmp/pp/f_eq.png')
# F2 robustness
fig,ax=plt.subplots(1,4,figsize=(11.5,2.9),dpi=170)
S=M.apply(sh);cols=pd.MultiIndex.from_tuples(S.index,names=['look','wick','k','fin','sal']);S.index=cols
a=ax[0];a.hist(S.values,bins=24,color='#9ec2f7',ec='white');a.axvline(S[(20,0.4,1.0,900,959)],color='#a25a34',lw=1.6);a.set_title('A · 270 variants: Sharpe',fontsize=8.5,loc='left')
a.text(S[(20,0.4,1.0,900,959)],a.get_ylim()[1]*0.9,' regla\n congelada',fontsize=6.5,color='#a25a34');a.set_xlabel('Sharpe 2019–26')
H=S.groupby(level=['look','wick']).median().unstack();b=ax[1];im=b.imshow(H.values,cmap='Blues',vmin=0.8,vmax=1.5,aspect='auto')
b.set_xticks(range(3),[f'{w:.1f}'.replace('.',',') for w in H.columns]);b.set_yticks(range(5),H.index);b.set_xlabel('metxa del curt');b.set_ylabel('sessions de la banda')
for i in range(5):
  for j in range(3):b.text(j,i,f'{H.values[i,j]:.2f}'.replace('.',','),ha='center',va='center',fontsize=7)
b.set_title('B · Mediana del Sharpe per paràmetre',fontsize=8.5,loc='left')
c=ax[2];yy=WF.index.year;Y=sorted(set(yy));w=.38;xx=np.arange(len(Y))
c.bar(xx-w/2,[sh(WF.fija[str(y)]) for y in Y],w,color='#a25a34',label='regla congelada');c.bar(xx+w/2,[sh(WF.wf2[str(y)]) for y in Y],w,color='#16a34a',label='walk-forward (tria amb 2 anys previs)')
c.axhline(0,color='#333',lw=.7);c.set_xticks(xx,[str(y) for y in Y]);c.legend(frameon=False,fontsize=6.3,loc='upper left');c.set_title(f'C · Walk-forward: {sh(WF.fija):.2f} vs {sh(WF.wf2):.2f}'.replace('.',','),fontsize=8.5,loc='left');c.grid(axis='y',alpha=.25)
d=ax[3];d.hist(logits,bins=25,color='#c4b5fd',ec='white');d.axvline(0,color='#333',lw=.8);d.set_title(f'D · PBO = {(logits<=0).mean():.2f} (CSCV, 252 talls)'.replace('.',','),fontsize=8.5,loc='left');d.set_xlabel('logit del rang fora de mostra')
plt.tight_layout();plt.savefig('/tmp/pp/f_rob.png')
# F3 MC fan + prop
rng=np.random.default_rng(3);n=252;Pn=10000
def boot(x):
  st=rng.integers(len(x),size=(Pn,(n+4)//5));idx=(st[:,:,None]+np.arange(5)).reshape(Pn,-1)[:,:n]%len(x);return x[idx]
BA=boot(stp.values);BC=boot(pd.read_pickle('/tmp/ps2/preC.pkl')['r'].values)
fig,ax=plt.subplots(1,2,figsize=(11,3.5),dpi=170)
a=ax[0];t=np.arange(1,n+1)
for B,col,lab in [(BA,'#1f6feb','mostreig 2019–26'),(BC,'#d97706','mostreig 2006–26 (realista)')]:
  E=1000*np.cumprod(1+3*B,axis=1);q=np.quantile(E,[.05,.25,.5,.75,.95],axis=0)
  a.fill_between(t,q[0],q[4],color=col,alpha=.10);a.fill_between(t,q[1],q[3],color=col,alpha=.22);a.plot(t,q[2],color=col,lw=1.5,label=f'{lab}: mediana '+f'{q[2,-1]:,.0f}'.replace(',','.')+' · percentil 5: '+f'{q[0,-1]:,.0f}'.replace(',','.'))
  print(lab,'3x med',q[2,-1],'p5',q[0,-1],'P(loss)',(E[:,-1]<1000).mean())
a.axhline(1000,color='#333',lw=.6);a.set_title('Monte Carlo a 1 any · palanquejament 3x · stop 1 % · 1.000 USD',fontsize=9,loc='left');a.set_xlabel('sessions');a.legend(frameon=False,fontsize=7,loc='upper left');a.grid(alpha=.25)
b=ax[1];grp=['Topstep\n3 MNQ','Topstep\n4 MNQ','Topstep\n8 MNQ','Apex\n3 MNQ','Apex\n4 MNQ','Apex\n8 MNQ']
A_=[1931,2182,1715,1466,1890,2871];B_=[51,-22,-537,130,521,1439];C_=[997,1206,749,926,1273,1998];Z_=[-207,-230,-822,192,331,741]
w=.2;xx=np.arange(6)
for k,(v,col,lab) in enumerate([(A_,'#1f6feb','2019–26'),(B_,'#9ec2f7','2025–26'),(C_,'#d97706','2006–26 (realista)'),(Z_,'#bbb','placebo: sense avantatge')]):
  b.bar(xx+(k-1.5)*w,v,w,color=col,label=lab)
b.axhline(0,color='#333',lw=.7);b.set_xticks(xx,grp,fontsize=7);b.legend(frameon=False,fontsize=6.5,ncol=2,loc='upper left');b.grid(axis='y',alpha=.25);b.set_ylim(-1000,3600)
b.set_title('Compte de 50.000 $ · guany net mitjà en 1 any (USD)',fontsize=9,loc='left')
plt.tight_layout();plt.savefig('/tmp/pp/f_mc.png')
