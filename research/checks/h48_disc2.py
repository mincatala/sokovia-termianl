import pandas as pd, numpy as np, sys
from scipy.stats import norm
sys.path.insert(0,'/home/user/sokovia-termianl/research')
from sokoresearch import polywxmaker as P
MK=sys.argv[1] if len(sys.argv)>1 else 'pm_wx_test_markets'; TR=sys.argv[2] if len(sys.argv)>2 else 'pm_wx_test_trades'
ev=pd.read_parquet('/tmp/w/wx/ev48.parquet'); M=pd.read_parquet('/tmp/w/wx/M48.parquet')
_,T=P.panel(MK,TR)
# point-in-time calibration: per (city,kind) residual stats from events whose day ended before the forecast is known
ev=ev.sort_values('known')
cal=ev[(ev.lead>=24)&(ev.lead<=60)].dropna(subset=['res']).drop_duplicates('event',keep='last')[['event','city','kind','unit','dayend','res']].sort_values('dayend')
def calib(row_known, city, kind, unit, hist):
    h=hist[(hist.dayend<=row_known)]
    g=h[h.unit==unit]; c=g[(g.city==city)&(g.kind==kind)]
    gm,gv=(g.res.mean(),g.res.var()) if len(g)>=20 else ((0.8,1.5**2) if unit=='c' else (1.2,2.8**2))
    n=len(c); k=10
    if n>=2: b=(n*c.res.mean()+k*gm)/(n+k); v=((n-1)*c.res.var()+k*gv)/(n-1+k)
    else: b,v=gm,gv
    return b,np.sqrt(v)
ev=ev[(ev.lead>=12)&(ev.lead<=72)].copy()
bs=[calib(r.known,r.city,r.kind,r.unit,cal) for r in ev.itertuples()]
ev['bias']=[x[0] for x in bs]; ev['sig']=[x[1] for x in bs]
ev['mu']=ev.fc+ev.bias
ev.to_parquet('/tmp/w/wx/ev48c.parquet')
# decision panel: each market x whole hour 48h..12h before day end; latest forecast known by then; ref = last trade Yes price
end=M.set_index('id'); out=[]
EVg={k:g.sort_values('known') for k,g in ev.groupby('event')}
for i,g in T.groupby('id',sort=False):
    if i not in end.index: continue
    m=end.loc[i]; f=EVg.get(m.event)
    if f is None: continue
    ts=g.ts.values; py=g.py.values
    for h in pd.date_range((m.dayend-pd.Timedelta(hours=48)).ceil('h'), m.dayend-pd.Timedelta(hours=12), freq='3h'):
        k=np.searchsorted(ts,h.to_datetime64(),side='left')-1
        if k<0: continue
        ff=f[f.known<=h]
        if not len(ff): continue
        r=ff.iloc[-1]
        lo=m.lo-0.5 if np.isfinite(m.lo) else -np.inf; hi=m.hi+0.5 if np.isfinite(m.hi) else np.inf
        if m.unit=='f' and np.isfinite(m.lo) and np.isfinite(m.hi) and m.hi>m.lo: pass
        pm=norm.cdf((hi-r.mu)/r.sig)-norm.cdf((lo-r.mu)/r.sig)
        out.append((i,m.event,h,py[k],pm,m.p0,(h-pd.Timestamp(ts[k]).tz_localize('UTC')).total_seconds()/3600))
D=pd.DataFrame(out,columns=['id','ev','h','p','pm','y','age_h'])
D.to_parquet('/tmp/w/wx/D48.parquet')
D['half']=np.where(D.h<pd.Timestamp('2026-08-01',tz='UTC'),'Feb-Jul','Aug-Dec')
for hf,g in D.groupby('half'):
    print(hf,'snapshots',len(g),'markets',g.id.nunique(),' Brier price %.4f model %.4f'%(((g.p-g.y)**2).mean(),((g.pm-g.y)**2).mean()))
    f=g[g.age_h<3]; print('   last trade < 3h old: n %d  Brier price %.4f model %.4f'%(len(f),((f.p-f.y)**2).mean(),((f.pm-f.y)**2).mean()))
import statsmodels.api as sm
lg=lambda x:np.log(np.clip(x,1e-3,1-1e-3)/(1-np.clip(x,1e-3,1-1e-3)))
X=sm.add_constant(np.column_stack([lg(D.p),lg(D.pm)-lg(D.p)])); r=sm.Logit(D.y,X).fit(disp=0,cov_type='cluster',cov_kwds={'groups':pd.factorize(D.ev)[0]}); print(r.params.round(3).to_dict(), r.bse.round(3).to_dict())
