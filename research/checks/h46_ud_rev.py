import sys; sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polyupdown as P
import pandas as pd, numpy as np, statsmodels.api as sm
U=pd.read_parquet('/tmp/sokodb/hist/pm_updown5.parquet'); U=U[U.up.notna()].sort_values(['asset','start'])
U['t0']=P.secs(U.start)
for a in sys.argv[1:]:
    t,c,v,tb=P.spot1s(a)
    g=U[U.asset==a].copy()
    i0=np.searchsorted(t,g.t0.values,'right')-1; i1=np.searchsorted(t,g.t0.values+300,'right')-1
    ok=(t[i0]==g.t0.values)&(t[i1]==g.t0.values+300)
    g['rb']=np.where(ok,np.log(c[i1]/c[i0]),np.nan)
    # 30-min vol per second
    lc=np.log(c); cum=np.r_[0,np.cumsum(np.diff(lc)**2)]; j=np.maximum(i0-1800,0)
    g['sig5']=np.sqrt((cum[i0]-cum[j])/np.maximum(i0-j,1))*np.sqrt(300)
    g['z']=g.rb/g.sig5
    g['agree']=((g.rb>=0)==(g.up==1))
    g=g[g.rb.notna()]
    print(a,'windows',len(g),'Binance sign agrees with outcome %.4f'%g.agree.mean(),'| when |z|<0.1: %.3f'%g[g.z.abs()<0.1].agree.mean())
    g['gap']=g.t0.diff(); g['up_p']=g.up.shift(); g['z_p']=g.z.shift(); g['dis_p']=(~g.agree).shift().astype(float)
    g['zsgn_p']=np.sign(g.z_p)
    # disagreement direction: outcome up but binance down -> oracle end too high -> expect next down
    g['odd_p']=np.where(g.dis_p==1,np.where(g.up_p==1,1,-1),0)
    h=g[(g.gap==300)&g.z_p.notna()].copy(); h['half']=np.where(h.start<'2026-07-01','H1','H2')
    for hh,x in h.groupby('half'):
        X=sm.add_constant(np.c_[2*x.up_p-1, x.z_p.clip(-4,4), x.odd_p]); y=x.up.values
        r=sm.Logit(y,X).fit(disp=0)
        print('  ',hh,'n',len(x),'logit coefs [const, prev outcome ±1, prev Binance z, oracle-disagree dir]',np.round(r.params,3),'t',np.round(r.tvalues,1))
        print('     P(up) | prev outcome up & Binance down: %.3f (n %d); prev down & Binance up: %.3f (n %d); agree-up %.3f agree-down %.3f'%(
          x[(x.odd_p==1)].up.mean(),(x.odd_p==1).sum(),x[(x.odd_p==-1)].up.mean(),(x.odd_p==-1).sum(),x[(x.odd_p==0)&(x.up_p==1)].up.mean(),x[(x.odd_p==0)&(x.up_p==0)].up.mean()))
    g.to_parquet(f'/tmp/w/ud_rev_{a}.parquet')
